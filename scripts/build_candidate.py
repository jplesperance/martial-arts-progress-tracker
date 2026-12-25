"""Build clean, locked amd64 candidate artifacts and record their actual identities."""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import yaml
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name


class BuildError(RuntimeError):
    """Candidate input or artifact identity could not be established."""


POLICY_LOOKUP_SOURCE = "deploy/password-policy/lookup.sha256"
POLICY_LOOKUP_RUNTIME = "/app/" + POLICY_LOOKUP_SOURCE
POLICY_LOOKUP_SHA256 = "82c75ea168b2813185708c4c36eea5d936b87164b6b83091f1a29a43070f90c0"

BASE_IMAGES = {"python", "alpine"}
BUILD_STAGES = ("uv-build", "frontend-build", "python-build", "runtime", "proxy-build", "proxy")
STAGE_DEPENDENCIES = {
    "python-build": ("uv-build",),
    "runtime": ("python-build", "frontend-build"),
    "proxy": ("proxy-build",),
}
LOCK_INPUTS = (
    "uv.lock",
    "frontend/pnpm-lock.yaml",
    "deploy/uv/Cargo.lock",
    "deploy/pnpm/Cargo.lock",
    "deploy/caddy/go.mod",
    "deploy/caddy/go.sum",
    "deploy/scanners/gitleaks/go.mod",
    "deploy/scanners/gitleaks/go.sum",
    "deploy/scanners/gitleaks/linked-modules.txt",
    "deploy/scanners/trivy/go.mod",
    "deploy/scanners/trivy/go.sum",
    "deploy/scanners/trivy/linked-modules.txt",
)

NODE_LIBC_PROBE = (
    "process.platform === 'linux' && process.arch === 'x64' ? "
    "(process.report.getReport().header.glibcVersionRuntime ? 'glibc' : 'musl') : 'unsupported'"
)


def run(args: list[str], root: Path) -> str:
    try:
        return subprocess.run(  # noqa: S603 - fixed command templates and validated candidate inputs
            args,
            cwd=root,
            check=True,
            text=True,
            capture_output=True,
            timeout=1800,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise BuildError(f"candidate command failed: {args[0]}") from exc


def digest_file(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def check_installed_tool(name: str, expected: str) -> Path:
    path = shutil.which(name)
    if not path or digest_file(Path(path)) != expected:
        raise BuildError(f"unexpected {name} executable digest")
    return Path(path)


def verify_inputs(root: Path, inputs: dict[str, str]) -> None:
    if not inputs:
        raise BuildError("missing source inventory")
    for name, expected in inputs.items():
        path = root / name
        if (
            Path(name).is_absolute()
            or ".." in Path(name).parts
            or not re.fullmatch(r"[a-f0-9]{64}", expected)
            or not path.resolve().is_relative_to(root.resolve())
            or path.is_symlink()
            or not path.is_file()
        ):
            raise BuildError("invalid candidate input path")
        if digest_file(path) != expected:
            raise BuildError("candidate source drift")


def image_references(manifest: dict[str, Any], dockerfile: str) -> dict[str, str]:
    images = {key: entry["reference"] for key, entry in manifest["images"].items()}
    if set(images) != BASE_IMAGES or any(
        not re.fullmatch(r"[a-zA-Z0-9./:_-]+@sha256:[0-9a-f]{64}", value)
        for value in images.values()
    ):
        raise BuildError("invalid pinned image inventory")
    froms = re.findall(r"^FROM\s+(\S+)", dockerfile, re.M)
    external_copies = re.findall(r"^COPY --from=(\S+@sha256:[0-9a-f]+)", dockerfile, re.M)
    if set(froms + external_copies) != set(images.values()):
        raise BuildError("Dockerfile input differs from approved pins")
    return images


def image_id(root: Path, reference: str) -> str:
    output = run(
        ["docker", "image", "inspect", "--format", "{{.Id}} {{.Os}}/{{.Architecture}}", reference],
        root,
    ).split()
    if (
        len(output) != 2
        or not re.fullmatch(r"sha256:[a-f0-9]{64}", output[0])
        or output[1] != "linux/amd64"
    ):
        raise BuildError("image identity or platform mismatch")
    return output[0]


def clean_source(root: Path) -> tuple[str, dict[str, str]]:
    if run(["git", "status", "--porcelain", "--untracked-files=all"], root):
        raise BuildError("a clean committed candidate is required")
    revision = run(["git", "rev-parse", "HEAD"], root)
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise BuildError("invalid Git revision")
    files = run(["git", "ls-files", "-z"], root).split("\0")
    inputs = {name: digest_file(root / name) for name in files if name}
    verify_inputs(root, inputs)
    return revision, inputs


def requirements_inventory(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in path.read_text().splitlines():
        line = line.strip().removesuffix("\\").strip()
        if not line or line.startswith(("#", "--hash=")):
            continue
        requirement = Requirement(line)
        if requirement.marker and not requirement.marker.evaluate():
            continue
        versions = list(requirement.specifier)
        if len(versions) != 1 or versions[0].operator != "==" or requirement.url:
            raise BuildError("locked exact requirements needed")
        name = canonicalize_name(requirement.name)
        if name in result and result[name] != versions[0].version:
            raise BuildError("conflicting resolved requirement")
        result[name] = versions[0].version
    if not result:
        raise BuildError("empty dependency graph")
    return result


def python_inventory(packages: dict[str, str]) -> dict[str, str]:
    return {str(canonicalize_name(name)): version for name, version in packages.items()}


def frontend_packages(report: list[dict[str, str]]) -> set[tuple[str, str]]:
    result = {(package["name"], package["version"]) for package in report}
    if len(result) != len(report) or not result or any(not all(item) for item in result):
        raise BuildError("invalid installed frontend inventory")
    return result


def check_pnpm_lock(
    lock: dict[str, Any], installed: list[dict[str, str]], *, libc: str = "glibc"
) -> None:
    if libc not in {"glibc", "musl"}:
        raise BuildError("unsupported frontend libc")
    expected = set()
    for identity, package in lock["packages"].items():
        name, version = identity.rsplit("@", 1)
        if not package["resolution"].get("integrity"):
            raise BuildError("unlocked frontend package integrity")
        if (
            "linux" in package.get("os", ["linux"])
            and "x64" in package.get("cpu", ["x64"])
            and libc in package.get("libc", [libc])
        ):
            expected.add((name, version))
    if frontend_packages(installed) != expected:
        raise BuildError("frontend installed graph differs from locked target")


def cargo_packages(path: Path) -> set[tuple[str, str]]:
    packages = tomllib.loads(path.read_text())["package"]
    result = {(package["name"], package["version"]) for package in packages}
    if len(result) != len(packages) or not result:
        raise BuildError("invalid Cargo lock inventory")
    return result


def check_uv_inventory(root: Path, evidence: Path) -> None:
    expected = cargo_packages(root / "deploy/uv/Cargo.lock")
    modules = (evidence / "uv-modules.txt").read_text()
    linked = set(re.findall(r"^([^\s]+) v([^\s]+)", modules, re.M))
    if ("uv", "0.14.0") not in linked or ("rsa", "0.10.0") not in linked or not linked <= expected:
        raise BuildError("resolved uv modules differ from approved Cargo lock")


def verify_password_policy_digest(value: str) -> None:
    if value != POLICY_LOOKUP_SHA256:
        raise BuildError("installed password policy differs from the approved artifact")


def container_digest(root: Path, identifier: str, executable: str) -> str:
    parts = run(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--entrypoint",
            "sha256sum",
            identifier,
            executable,
        ],
        root,
    ).split()
    if len(parts) != 2 or not re.fullmatch(r"[a-f0-9]{64}", parts[0]):
        raise BuildError("invalid container executable digest")
    return parts[0]


def go_requirements(path: Path) -> dict[str, str]:
    text = path.read_text()
    if re.search(r"^\s*(replace|exclude)\s", text, re.M):
        raise BuildError("unreviewed Go module replacement or exclusion")
    requirements = re.findall(
        r"^\s*(?:require\s+)?(\S+)\s+(v[^\s]+)(?:\s+// indirect)?$", text, re.M
    )
    result = dict(requirements)
    if not result or len(result) != len(requirements):
        raise BuildError("invalid Go module lock")
    return result


def check_go_inventory(root: Path, evidence: Path, go_version: str) -> None:
    expected = go_requirements(root / "deploy/caddy/go.mod")
    modules = (evidence / "proxy-modules.txt").read_text().splitlines()
    resolved = dict(line.split() for line in modules[1:])
    if any(resolved.get(name) != version for name, version in expected.items()):
        raise BuildError("resolved Go modules differ from lock")
    binary = (evidence / "proxy-binary-modules.txt").read_text().splitlines()
    if not binary or not binary[0].endswith(f": go{go_version}"):
        raise BuildError("unexpected proxy Go toolchain")
    linked = dict(
        (parts[1], parts[2]) for line in binary[1:] if (parts := line.split()) and parts[0] == "dep"
    )
    if (
        not linked
        or linked.get("github.com/caddyserver/caddy/v2")
        != expected.get("github.com/caddyserver/caddy/v2")
        or any(expected.get(name) != version for name, version in linked.items())
    ):
        raise BuildError("linked proxy modules differ from lock")


def write_report(path: Path, data: Any) -> None:
    with path.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")


def build(root: Path, evidence: Path) -> dict[str, Any]:
    revision, inputs = clean_source(root)
    required = {
        *LOCK_INPUTS,
        "deploy/caddy/go-toolchain.sha256",
        "deploy/caddy/main.go",
        "deploy/uv/source.sha256",
        "deploy/uv/rust-toolchain.sha256",
        "deploy/uv/reqsign.patch",
        "frontend/scripts/installed-inventory.mjs",
        "Dockerfile",
        "deploy/toolchain.lock.json",
        "compose.yaml",
    }
    if not required <= inputs.keys():
        raise BuildError("candidate lacks locked build inputs")
    manifest = json.loads((root / "deploy/toolchain.lock.json").read_text())
    if sys.version.split()[0] != manifest["bootstrap"]["python"]["version"]:
        raise BuildError("unexpected Python bootstrap")
    if run(["uv", "--version"], root).split()[1] != manifest["bootstrap"]["uv"]["version"]:
        raise BuildError("unexpected uv bootstrap")
    if run(["node", "--version"], root) != "v" + manifest["bootstrap"]["node"]["version"]:
        raise BuildError("unexpected Node bootstrap")
    if run(["pnpm", "--version"], root) != manifest["bootstrap"]["pnpm"]["version"]:
        raise BuildError("unexpected pnpm bootstrap")
    for tool in ("node", "pnpm"):
        check_installed_tool(tool, manifest["bootstrap"][tool]["executable_sha256"])
    docker_version = run(["docker", "version", "--format", "{{.Server.Version}}"], root)
    docker_major = docker_version.partition(".")[0]
    if not docker_major.isdigit() or int(docker_major) < 28:
        raise BuildError("maintained Docker 28 or later required for candidates")
    buildx_version = run(["docker", "buildx", "version"], root)
    run(["uv", "lock", "--check"], root)
    references = image_references(manifest, (root / "Dockerfile").read_text())
    base_ids = {}
    for key, reference in references.items():
        run(["docker", "pull", "--platform", "linux/amd64", reference], root)
        base_ids[key] = image_id(root, reference)
    stage_ids: dict[str, str] = {}
    stage_tags: dict[str, str] = {}
    build_id = uuid4().hex
    for target in BUILD_STAGES:
        tag = f"r001-candidate-{target}:{revision}-{build_id}"
        stage_tags[target] = tag
        contexts = []
        for dependency in STAGE_DEPENDENCIES.get(target, ()):
            if image_id(root, stage_tags[dependency]) != stage_ids[dependency]:
                raise BuildError("retained dependency stage identity changed")
            contexts.extend(
                ["--build-context", f"{dependency}=docker-image://{stage_tags[dependency]}"]
            )
        run(
            [
                "docker",
                "buildx",
                "build",
                "--no-cache",
                *contexts,
                "--platform",
                "linux/amd64",
                "--target",
                target,
                "--load",
                "--tag",
                tag,
                "--build-arg",
                f"R001_BUILD_VERSION={revision}",
                "--metadata-file",
                str(evidence / f"{target}-build.json"),
                ".",
            ],
            root,
        )
        stage_ids[target] = image_id(root, tag)
    reports = {
        f"{target}-build.json": digest_file(evidence / f"{target}-build.json")
        for target in stage_ids
    }
    output = run(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--entrypoint",
            "cat",
            stage_ids["uv-build"],
            "/build/uv-modules.txt",
        ],
        root,
    )
    report = evidence / "uv-modules.txt"
    report.write_text(output + "\n")
    reports[report.name] = digest_file(report)
    check_uv_inventory(root, evidence)
    if inputs.get(POLICY_LOOKUP_SOURCE) != POLICY_LOOKUP_SHA256:
        raise BuildError("candidate source password policy differs from the approved artifact")
    lookup = container_digest(root, stage_ids["runtime"], POLICY_LOOKUP_RUNTIME)
    verify_password_policy_digest(lookup)
    policy_report = evidence / "password-policy.sha256"
    policy_report.write_text(lookup + "\n")
    reports[policy_report.name] = digest_file(policy_report)
    uv_path = shutil.which("uv")
    uv_hash = container_digest(root, stage_ids["uv-build"], "/usr/local/bin/uv")
    if (
        not uv_path
        or digest_file(Path(uv_path)) != uv_hash
        or container_digest(root, stage_ids["python-build"], "/bin/uv") != uv_hash
    ):
        raise BuildError("host or Python builder uv differs from the approved source build")
    report = evidence / "uv-binary.sha256"
    report.write_text(uv_hash + "\n")
    reports[report.name] = digest_file(report)
    for target in ("python-build", "runtime"):
        output = run(
            [
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "--read-only",
                "--cap-drop",
                "ALL",
                "--entrypoint",
                "/app/.venv/bin/python",
                stage_ids[target],
                "-c",
                "import importlib.metadata as m,json; print(json.dumps({d.metadata['Name']: d.version for d in m.distributions()},sort_keys=True))",
            ],
            root,
        )
        report = evidence / f"{target}-packages.json"
        write_report(report, json.loads(output))
        reports[report.name] = digest_file(report)
    for name in ("modules.txt", "binary-modules.txt"):
        output = run(
            [
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "--read-only",
                "--cap-drop",
                "ALL",
                "--entrypoint",
                "cat",
                stage_ids["proxy-build"],
                f"/build/{name}",
            ],
            root,
        )
        report = evidence / f"proxy-{name}"
        report.write_text(output + "\n")
        reports[report.name] = digest_file(report)
    check_go_inventory(root, evidence, manifest["tools"]["go"]["version"])
    proxy_hash = container_digest(root, stage_ids["proxy-build"], "/usr/local/bin/caddy")
    if proxy_hash != container_digest(root, stage_ids["proxy"], "/usr/bin/caddy"):
        raise BuildError("proxy executable differs from retained build stage")
    report = evidence / "proxy-binary.sha256"
    report.write_text(proxy_hash + "\n")
    reports[report.name] = digest_file(report)
    frontend_libc = run(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--entrypoint",
            "node",
            stage_ids["frontend-build"],
            "-p",
            NODE_LIBC_PROBE,
        ],
        root,
    )
    if frontend_libc != manifest["images"]["alpine"]["libc"]:
        raise BuildError("frontend image libc differs from pinned platform")
    for tool, path in (("node", "/usr/bin/node"), ("pnpm", "/opt/pnpm/pnpm")):
        if (
            container_digest(root, stage_ids["frontend-build"], path)
            != manifest["bootstrap"][tool]["musl_executable_sha256"]
        ):
            raise BuildError(f"unexpected target {tool} executable digest")
    output = run(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--entrypoint",
            "node",
            stage_ids["frontend-build"],
            "/build/scripts/installed-inventory.mjs",
        ],
        root,
    )
    report = evidence / "frontend-packages.json"
    write_report(report, json.loads(output))
    reports[report.name] = digest_file(report)

    export = evidence / "runtime-requirements.txt"
    run(
        [
            "uv",
            "export",
            "--locked",
            "--no-default-groups",
            "--no-emit-project",
            "--format",
            "requirements-txt",
            "-o",
            str(export),
        ],
        root,
    )
    reports[export.name] = digest_file(export)
    expected_python = requirements_inventory(export)
    actual_python = python_inventory(json.loads((evidence / "runtime-packages.json").read_text()))
    if expected_python != actual_python:
        raise BuildError("Python runtime differs from locked graph")
    check_pnpm_lock(
        yaml.safe_load((root / "frontend/pnpm-lock.yaml").read_text()),
        json.loads(report.read_text()),
        libc=frontend_libc,
    )
    for key, identifier in {"app": stage_ids["runtime"], "proxy": stage_ids["proxy"]}.items():
        archive = evidence / f"{key}.tar"
        run(["docker", "save", "--output", str(archive), identifier], root)
        reports[archive.name] = digest_file(archive)
    if json.loads((evidence / "python-build-packages.json").read_text()) != json.loads(
        (evidence / "runtime-packages.json").read_text()
    ):
        raise BuildError("Python runtime inventory differs from build stage")
    verify_inputs(root, inputs)
    if clean_source(root) != (revision, inputs):
        raise BuildError("source changed during candidate build")
    return {
        "revision": revision,
        "platform": "linux/amd64",
        "frontend_libc": frontend_libc,
        "inputs": inputs,
        "locks": {key: inputs[key] for key in LOCK_INPUTS},
        "base_images": base_ids,
        "image_references": references,
        "stages": stage_ids,
        "stage_tags": stage_tags,
        "tool_versions": {
            "python": sys.version.split()[0],
            "uv": manifest["bootstrap"]["uv"]["version"],
            "node": manifest["bootstrap"]["node"]["version"],
            "pnpm": manifest["bootstrap"]["pnpm"]["version"],
            "docker": docker_version,
            "buildx": buildx_version,
        },
        "reports": reports,
        "created_at": datetime.now(UTC).isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        root = Path.cwd()
        evidence = args.evidence_dir.resolve()
        if (
            evidence.is_relative_to(root)
            or not evidence.is_dir()
            or evidence.stat().st_mode & 0o077
            or any(evidence.iterdir())
        ):
            raise BuildError("empty restricted external evidence directory required")
        result = build(root, evidence)
        write_report(evidence / "candidate.json", result)
    except (BuildError, OSError, ValueError, KeyError, TypeError):
        print("Candidate build failed")
        return 1
    print("Candidate artifacts identified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
