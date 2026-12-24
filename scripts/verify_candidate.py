"""Verify frozen candidate evidence and run independent current advisory checks."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from packaging.utils import canonicalize_name

from scripts.build_candidate import (
    BASE_IMAGES,
    BUILD_STAGES,
    LOCK_INPUTS,
    NODE_LIBC_PROBE,
    POLICY_LOOKUP_RUNTIME,
    POLICY_LOOKUP_SHA256,
    POLICY_LOOKUP_SOURCE,
    BuildError,
    cargo_packages,
    check_go_inventory,
    check_installed_tool,
    check_pnpm_lock,
    check_uv_inventory,
    clean_source,
    container_digest,
    digest_file,
    frontend_packages,
    go_requirements,
    image_id,
    python_inventory,
    requirements_inventory,
    run,
    verify_inputs,
    write_report,
)


class GateError(ValueError):
    """Required gate evidence is absent, stale or unsuccessful."""


MANUAL_SCOPES = {
    "auth-lifecycle",
    "authorization-policy",
    "account-storage",
    "security-events",
    "isolated-host",
    "firefox",
    "protected-storage",
    "operator-recovery",
    "journal",
    "vendor-tool-advisories",
    "provenance-review",
    "contract-review",
    "security-review",
    "dependency-review",
}


def timestamp(value: str) -> datetime:
    result = datetime.fromisoformat(value)
    if result.tzinfo is None:
        raise GateError("UTC timestamp required")
    return result.astimezone(UTC)


def check_freshness(record: dict[str, Any], started: datetime, ended: datetime) -> None:
    fetched = timestamp(record["retrieved_at"])
    if (
        not started <= fetched <= ended
        or record.get("live") is not True
        or not record.get("source")
    ):
        raise GateError("current advisory retrieval required")
    if "updated_at" in record and timestamp(record["updated_at"]) > fetched:
        raise GateError("advisory publication timestamp invalid")
    if "expires_at" in record and timestamp(record["expires_at"]) <= ended:
        raise GateError("advisory evidence expired")


def require_results(required: set[str], results: dict[str, Any], candidate: str) -> None:
    if not required <= results.keys():
        raise GateError("required evidence missing")
    for key in required:
        record = results[key]
        if record.get("outcome") != "PASS" or record.get("candidate") != candidate:
            raise GateError(f"required evidence failed or candidate mismatched: {key}")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text())


def report_path(directory: Path, name: str, digest: str) -> Path:
    if Path(name).name != name or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise GateError("invalid evidence reference")
    path = directory / name
    if (
        path.is_symlink()
        or not path.is_file()
        or path.stat().st_size == 0
        or digest_file(path) != digest
    ):
        raise GateError("report missing or changed")
    return path


def verify_record(record: dict[str, Any], directory: Path, candidate: str) -> None:
    if (
        record.get("candidate") != candidate
        or record.get("outcome") != "PASS"
        or type(record.get("exit_status")) is not int
        or record["exit_status"] != 0
    ):
        raise GateError("candidate verification did not pass")
    if not record.get("command") or not record.get("tool_version") or not record.get("scope"):
        raise GateError("command, tool and scope evidence required")
    if record.get("findings") != []:
        if not record.get("reviewer") or not isinstance(record.get("findings"), list):
            raise GateError("unresolved findings require explicit reviewed disposition")
        for finding in record["findings"]:
            check_disposition(finding, directory, candidate, datetime.now(UTC))
    report_path(directory, record["report"], record["sha256"])


def check_disposition(
    finding: dict[str, Any], directory: Path, candidate: str, now: datetime
) -> None:
    disposition = finding["disposition"]
    required = ("id", "severity", "discovered_at")
    if not all(finding.get(key) for key in required) or finding["severity"] not in {
        "critical",
        "high",
        "medium",
        "low",
    }:
        raise GateError("incomplete security finding")
    if disposition.get("candidate") != candidate or disposition.get("approved") is not True:
        raise GateError("candidate-specific disposition required")
    if not all(
        disposition.get(key)
        for key in (
            "owner",
            "reviewer",
            "approved_by",
            "justification",
            "compensating_controls",
            "remediation_plan",
        )
    ):
        raise GateError("disposition missing explicit approval or controls")
    if (
        not timestamp(finding["discovered_at"])
        <= timestamp(disposition["approved_at"])
        <= now
        < timestamp(disposition["expires_at"])
    ):
        raise GateError("disposition approval or expiration invalid")
    if not now < timestamp(disposition["remediation_due"]) <= timestamp(disposition["expires_at"]):
        raise GateError("disposition remediation deadline invalid")
    report_path(directory, disposition["approval_report"], disposition["approval_sha256"])


def check_image_report(scan: dict[str, Any], sbom: dict[str, Any], identifier: str) -> None:
    if image_findings(scan, identifier):
        raise GateError("image scan found vulnerabilities")
    check_sbom_report(sbom)


def finding_identity(
    advisory: str, package: str, version: str, target: str, severity: str
) -> dict[str, str]:
    if not all((advisory, package, version, target)):
        raise GateError("incomplete vulnerability identification")
    identity = {"advisory": advisory, "package": package, "version": version, "target": target}
    digest = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    return {"id": digest, **identity, "severity": severity.lower()}


def image_findings(scan: dict[str, Any], identifier: str) -> list[dict[str, str]]:
    if (
        scan.get("Metadata", {}).get("ImageID") != identifier
        or scan.get("ArtifactType") != "container_image"
    ):
        raise GateError("image scan does not identify the exact image")
    if not isinstance(scan.get("Results"), list):
        raise GateError("image scan scope unavailable")
    if not any(
        result.get("Class") == "os-pkgs"
        and result.get("Type") == "alpine"
        and result.get("Packages")
        for result in scan["Results"]
    ):
        raise GateError("Alpine package inventory unavailable")
    if any(result.get("Secrets") for result in scan["Results"]):
        raise GateError("image scan found secrets")
    os_metadata = scan["Metadata"].get("OS") or {}
    if os_metadata.get("EOSL") or os_metadata.get("Eosl"):
        raise GateError("image operating system reached end of support")
    return [
        finding_identity(
            v["VulnerabilityID"],
            v["PkgName"],
            v["InstalledVersion"],
            result["Target"],
            v.get("Severity", "unknown"),
        )
        for result in scan["Results"]
        for v in (result.get("Vulnerabilities") or [])
    ]


def go_module_findings(scan: dict[str, Any], expected: dict[str, str]) -> list[dict[str, str]]:
    results = scan.get("Results", [])
    if (
        scan.get("ArtifactType") != "filesystem"
        or len(results) != 1
        or results[0].get("Type") != "gomod"
        or results[0].get("Target") != "go.mod"
    ):
        raise GateError("Go module scan scope unavailable")
    result = results[0]
    actual = {
        package["Name"]: package["Version"]
        for package in result["Packages"]
        if package.get("Relationship") != "root"
    }
    if actual != expected:
        raise GateError("Go scanned graph differs from lock")
    return [
        finding_identity(
            v["VulnerabilityID"],
            v["PkgName"],
            v["InstalledVersion"],
            "go.mod",
            v.get("Severity", "unknown"),
        )
        for v in (result.get("Vulnerabilities") or [])
    ]


def cargo_module_findings(
    scan: dict[str, Any], expected: set[tuple[str, str]]
) -> list[dict[str, str]]:
    results = scan.get("Results", [])
    if (
        scan.get("ArtifactType") != "filesystem"
        or len(results) != 1
        or results[0].get("Type") != "cargo"
        or results[0].get("Target") != "Cargo.lock"
    ):
        raise GateError("Cargo scan scope unavailable")
    result = results[0]
    actual = {(package["Name"], package["Version"]) for package in result["Packages"]}
    if actual != expected:
        raise GateError("Cargo scanned graph differs from lock")
    return [
        finding_identity(
            v["VulnerabilityID"],
            v["PkgName"],
            v["InstalledVersion"],
            "Cargo.lock",
            v.get("Severity", "unknown"),
        )
        for v in (result.get("Vulnerabilities") or [])
    ]


def scanner_binary_findings(scan: dict[str, Any], root: Path) -> list[dict[str, str]]:
    results = scan.get("Results", [])
    if (
        scan.get("ArtifactType") != "filesystem"
        or {r.get("Target") for r in results} != {"gitleaks", "trivy"}
        or len(results) != 2
    ):
        raise GateError("standalone scanner binary scope unavailable")
    findings: list[dict[str, str]] = []
    for result in results:
        tool = result["Target"]
        expected = dict(
            line.split()
            for line in (root / "deploy/scanners" / tool / "linked-modules.txt")
            .read_text()
            .splitlines()
        )
        actual = {
            p["Name"]: p["Version"] for p in result["Packages"] if p.get("Relationship") != "root"
        }
        if result.get("Type") != "gobinary" or actual != expected:
            raise GateError("standalone scanner linked module graph differs from lock")
        findings.extend(
            finding_identity(
                v["VulnerabilityID"],
                v["PkgName"],
                v["InstalledVersion"],
                tool,
                v.get("Severity", "unknown"),
            )
            for v in (result.get("Vulnerabilities") or [])
        )
    return findings


def check_sbom_report(sbom: dict[str, Any]) -> None:
    if (
        sbom.get("bomFormat") != "CycloneDX"
        or not sbom.get("metadata", {}).get("component")
        or not isinstance(sbom.get("components"), list)
        or not sbom["components"]
    ):
        raise GateError("image SBOM missing actual component metadata")


def execute(
    args: list[str],
    directory: Path,
    name: str,
    candidate: str,
    scope: str,
    tool_version: str,
    *,
    env: dict[str, str] | None = None,
    output_file: bool = False,
) -> dict[str, Any]:
    report = directory / name
    if report.exists():
        raise GateError("evidence report already exists")
    started = datetime.now(UTC)
    try:
        result = subprocess.run(  # noqa: S603 - fixed command templates, exact reviewed inputs
            args,
            capture_output=True,
            timeout=1800,
            env=env,
            check=False,
        )
        if not output_file:
            with report.open("xb") as handle:
                handle.write(result.stdout)
        ended = datetime.now(UTC)
        entry = {
            "candidate": candidate,
            "scope": scope,
            "command": args,
            "tool_version": tool_version,
            "started_at": started.isoformat(),
            "ended_at": ended.isoformat(),
            "exit_status": result.returncode,
            "outcome": "PASS"
            if result.returncode == 0 and report.is_file() and report.stat().st_size
            else "FAIL",
            "report": name,
            "sha256": digest_file(report) if report.is_file() else "",
            "findings": [],
        }
    except (OSError, subprocess.SubprocessError):
        ended = datetime.now(UTC)
        entry = {
            "candidate": candidate,
            "scope": scope,
            "command": args,
            "tool_version": tool_version,
            "started_at": started.isoformat(),
            "ended_at": ended.isoformat(),
            "exit_status": None,
            "outcome": "BLOCKED",
            "report": name,
            "sha256": "",
            "findings": [],
        }
    write_report(directory / f"{name}.record.json", entry)
    return entry


def check_python_audit(report: dict[str, Any], expected: dict[str, str]) -> None:
    if python_findings(report, expected):
        raise GateError("Python vulnerabilities reported")


def python_findings(report: dict[str, Any], expected: dict[str, str]) -> list[dict[str, str]]:
    dependencies = report["dependencies"]
    observed = {}
    findings = []
    for dependency in dependencies:
        if dependency.get("skip_reason") or not isinstance(dependency.get("vulns"), list):
            raise GateError("Python audit skipped dependency or lacks vulnerability data")
        name = canonicalize_name(dependency["name"])
        version = dependency["version"]
        observed[name] = version
        for vulnerability in dependency["vulns"]:
            # pip-audit's PyPI report does not provide a severity classification.
            findings.append(finding_identity(vulnerability["id"], name, version, "pypi", "unknown"))
    if observed != expected or len(dependencies) != len(expected):
        raise GateError("Python audit graph mismatch")
    return findings


def pnpm_findings(report: dict[str, Any], expected_count: int) -> list[dict[str, str]]:
    metadata = report["metadata"]
    advisories = report["advisories"]
    if metadata["totalDependencies"] != expected_count or sum(
        metadata["vulnerabilities"].values()
    ) != len(advisories):
        raise GateError("pnpm audit graph or finding count mismatch")
    return [
        finding_identity(
            str(advisory["id"]),
            advisory["module_name"],
            advisory["vulnerable_versions"],
            "pnpm-lock",
            advisory["severity"],
        )
        for advisory in advisories.values()
    ]


def check_pnpm_signatures(path: Path, expected_count: int) -> None:
    matches = re.findall(
        r"^(\d+) packages have verified registry signatures$", path.read_text(), re.M
    )
    if matches != [str(expected_count)]:
        raise GateError("pnpm registry signature scope mismatch")


def classify_scan_result(record: dict[str, Any], findings: list[dict[str, str]]) -> None:
    if len({entry["id"] for entry in findings}) != len(findings):
        raise GateError("duplicate finding identity")
    record["findings"] = findings
    if record["exit_status"] == 0 and not findings:
        record["outcome"] = "PASS"
    elif record["exit_status"] == 1 and findings:
        record["outcome"] = "REVIEW_REQUIRED"
    else:
        raise GateError("scanner execution status inconsistent with findings")


def verify_audit_collection(record: dict[str, Any], directory: Path, candidate: str) -> None:
    if record.get("outcome") == "PASS":
        if record.get("findings") != []:
            raise GateError("audit pass contains unresolved findings")
        verify_record(record, directory, candidate)
        return
    if (
        record.get("outcome") != "REVIEW_REQUIRED"
        or record.get("candidate") != candidate
        or type(record.get("exit_status")) is not int
        or record["exit_status"] != 1
        or not record.get("findings")
    ):
        raise GateError("audit execution failed or evidence is incomplete")
    if not record.get("command") or not record.get("tool_version") or not record.get("scope"):
        raise GateError("missing audit command, tool or scope")
    report_path(directory, record["report"], record["sha256"])


def verify_audit_dispositions(
    record: dict[str, Any], dispositions: list[dict[str, Any]], review_dir: Path, candidate: str
) -> None:
    findings = {finding["id"]: finding for finding in record["findings"]}
    reviewed = {entry["id"]: entry for entry in dispositions}
    if reviewed.keys() != findings.keys() or len(reviewed) != len(dispositions):
        raise GateError("missing or duplicate finding-specific review")
    now = datetime.now(UTC)
    for key, finding in findings.items():
        entry = reviewed[key]
        if (
            entry.get("candidate") != candidate
            or entry.get("scope") != record["scope"]
            or entry.get("scan_sha256") != record["sha256"]
            or not entry.get("reviewer")
            or not entry.get("justification")
        ):
            raise GateError("finding review does not bind exact candidate and scanner report")
        if not timestamp(record["ended_at"]) <= timestamp(entry["reviewed_at"]) <= now:
            raise GateError("finding review predates scanner evidence or is in the future")
        report_path(review_dir, entry["evidence_report"], entry["evidence_sha256"])
        classification = entry.get("classification")
        if classification == "not_applicable":
            continue
        if classification != "risk_accepted":
            raise GateError("applicable vulnerability unresolved")
        if finding["severity"] != "unknown" and entry.get("severity") != finding["severity"]:
            raise GateError("finding severity differs from scanner")
        if timestamp(entry["discovered_at"]) > timestamp(record["ended_at"]):
            raise GateError("finding discovery time postdates scanner finding")
        check_disposition(entry, review_dir, candidate, now)


def candidate_identity(
    root: Path, path: Path, *, inspect_images: bool = True
) -> tuple[dict[str, Any], str]:
    data = read_json(path)
    verify_inputs(root, data["inputs"])
    if (
        clean_source(root) != (data["revision"], data["inputs"])
        or data["platform"] != "linux/amd64"
    ):
        raise GateError("candidate source or platform changed")
    if data["locks"] != {name: digest_file(root / name) for name in LOCK_INPUTS}:
        raise GateError("lock digest mismatch")
    expected_libc = read_json(root / "deploy/toolchain.lock.json")["images"]["alpine"]["libc"]
    if data.get("frontend_libc") != expected_libc:
        raise GateError("candidate frontend libc differs from approved image")
    if set(data["stages"]) != set(BUILD_STAGES) or set(data["base_images"]) != BASE_IMAGES:
        raise GateError("incomplete image scope")
    required_reports = {
        "frontend-build-build.json",
        "python-build-build.json",
        "runtime-build.json",
        "proxy-build.json",
        "proxy-build-build.json",
        "uv-build-build.json",
        "uv-modules.txt",
        "uv-binary.sha256",
        "proxy-modules.txt",
        "proxy-binary-modules.txt",
        "proxy-binary.sha256",
        "frontend-packages.json",
        "python-build-packages.json",
        "runtime-packages.json",
        "runtime-requirements.txt",
        "password-policy.sha256",
        "app.tar",
        "proxy.tar",
    }
    if not required_reports <= data["reports"].keys():
        raise GateError("candidate report inventory incomplete")
    for identifier in [*data["stages"].values(), *data["base_images"].values()]:
        if not re.fullmatch(r"sha256:[a-f0-9]{64}", identifier) or (
            inspect_images and image_id(root, identifier) != identifier
        ):
            raise GateError("candidate image identity mismatch")
    for name, digest in data["reports"].items():
        report_path(path.parent, name, digest)
    if (
        data["inputs"].get(POLICY_LOOKUP_SOURCE) != POLICY_LOOKUP_SHA256
        or (path.parent / "password-policy.sha256").read_text().strip() != POLICY_LOOKUP_SHA256
        or (
            inspect_images
            and container_digest(root, data["stages"]["runtime"], POLICY_LOOKUP_RUNTIME)
            != POLICY_LOOKUP_SHA256
        )
    ):
        raise GateError("candidate password policy identity mismatch")
    check_go_inventory(
        root, path.parent, read_json(root / "deploy/toolchain.lock.json")["tools"]["go"]["version"]
    )
    check_uv_inventory(root, path.parent)
    return data, digest_file(path)


def audit(root: Path, candidate_path: Path, directory: Path, gate: str) -> bool:
    data, candidate = candidate_identity(root, candidate_path)
    started = datetime.now(UTC)
    env = dict(os.environ)
    env["PIP_AUDIT_CACHE_DIR"] = str(directory / "pypi-cache")
    env["XDG_CACHE_HOME"] = str(directory / "pnpm-cache")
    env["npm_config_prefer_online"] = "true"
    env["npm_config_registry"] = "https://registry.npmjs.org"
    env["TRIVY_CACHE_DIR"] = str(directory / "trivy-cache")
    env["TRIVY_DISABLE_TELEMETRY"] = "true"
    env["TRIVY_SKIP_VERSION_CHECK"] = "true"
    toolchain = read_json(root / "deploy/toolchain.lock.json")
    check_installed_tool("uv", (candidate_path.parent / "uv-binary.sha256").read_text().strip())
    for tool in ("node", "pnpm"):
        check_installed_tool(tool, toolchain["bootstrap"][tool]["executable_sha256"])
    scanner_dir = directory / "scanner-binaries"
    scanner_dir.mkdir(mode=0o700)
    for tool in ("gitleaks", "trivy"):
        expected = toolchain["tools"][tool]["executable_sha256"]
        scanner_path = check_installed_tool(tool, expected)
        shutil.copyfile(scanner_path, scanner_dir / tool)
        (scanner_dir / tool).chmod(0o700)
        if digest_file(scanner_dir / tool) != expected:
            raise GateError("standalone scanner executable changed")
    versions = {
        "uv": (run(["uv", "--version"], root), f"uv {toolchain['bootstrap']['uv']['version']}"),
        "pnpm": (run(["pnpm", "--version"], root), toolchain["bootstrap"]["pnpm"]["version"]),
        "node": (run(["node", "--version"], root), "v" + toolchain["bootstrap"]["node"]["version"]),
        "pip-audit": (
            run(["uv", "run", "--no-sync", "pip-audit", "--version"], root),
            "pip-audit 2.10.1",
        ),
        "trivy": (
            run(["trivy", "--version"], root),
            f"Version: {toolchain['tools']['trivy']['version']}",
        ),
    }
    if any(
        not actual.splitlines() or (actual.splitlines()[0].split(" (")[0] != expected)
        for actual, expected in versions.values()
    ):
        raise GateError("unexpected audit tool versions")
    records: dict[str, Any] = {}

    def invoke(
        key: str, args: list[str], name: str, version: str, *, output: bool = False
    ) -> dict[str, Any]:
        record = execute(
            args, directory, name, candidate, key, version, env=env, output_file=output
        )
        records[key] = record
        return record

    for scope, groups in (("runtime", []), ("dev", ["--group", "dev"])):
        requirements = directory / f"audit-{scope}.txt"
        export = invoke(
            f"export-{scope}",
            [
                "uv",
                "export",
                "--locked",
                "--no-default-groups",
                *groups,
                "--no-emit-project",
                "--format",
                "requirements-txt",
                "-o",
                str(requirements),
            ],
            requirements.name,
            toolchain["bootstrap"]["uv"]["version"],
            output=True,
        )
        if export["outcome"] != "PASS":
            continue
        report = directory / f"audit-{scope}.json"
        result = invoke(
            f"python-{scope}",
            [
                "uv",
                "run",
                "--no-sync",
                "pip-audit",
                "--require-hashes",
                "--disable-pip",
                "--vulnerability-service",
                "pypi",
                "--strict",
                "--cache-dir",
                str(directory / f"pypi-{scope}-cache"),
                "-r",
                str(requirements),
                "-f",
                "json",
                "-o",
                str(report),
            ],
            report.name,
            "pip-audit 2.10.1",
            output=True,
        )
        result.update(
            source="https://pypi.org",
            live=result["exit_status"] in (0, 1),
            retrieved_at=result["ended_at"],
        )
        try:
            expected = requirements_inventory(requirements)
            if scope == "runtime":
                installed = python_inventory(
                    read_json(candidate_path.parent / "runtime-packages.json")
                )
            else:
                import importlib.metadata as metadata

                installed = python_inventory(
                    {d.metadata["Name"]: d.version for d in metadata.distributions()}
                )
            if expected != installed:
                raise GateError("installed Python graph mismatch")
            classify_scan_result(result, python_findings(read_json(report), expected))
            check_freshness(result, started, datetime.now(UTC))
        except (GateError, BuildError, OSError, ValueError, KeyError, TypeError):
            result["outcome"] = "FAIL"
    pnpm = toolchain["bootstrap"]["pnpm"]["version"]
    pnpm_report = invoke(
        "pnpm-audit",
        ["pnpm", "--dir", "frontend", "audit", "--json"],
        "pnpm-audit.json",
        pnpm,
    )
    inventory = invoke(
        "pnpm-inventory",
        ["node", "frontend/scripts/installed-inventory.mjs"],
        "pnpm-inventory.json",
        pnpm,
    )
    signatures = invoke(
        "pnpm-signatures",
        ["pnpm", "--dir", "frontend", "audit", "signatures"],
        "pnpm-signatures.txt",
        pnpm,
    )
    target_signatures = invoke(
        "pnpm-target-signatures",
        [
            "docker",
            "run",
            "--rm",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--user",
            "1000:1000",
            "--tmpfs",
            "/run/pnpm-audit-cache:rw,nosuid,nodev,noexec,size=512m,mode=0700,uid=1000,gid=1000",
            "--env",
            "HOME=/run/pnpm-audit-cache",
            "--env",
            "XDG_CACHE_HOME=/run/pnpm-audit-cache",
            "--env",
            "TMPDIR=/run/pnpm-audit-cache",
            "--env",
            "npm_config_registry=https://registry.npmjs.org",
            "--workdir",
            "/build",
            "--entrypoint",
            "pnpm",
            data["stages"]["frontend-build"],
            "audit",
            "signatures",
        ],
        "pnpm-target-signatures.txt",
        pnpm,
    )
    target_signatures.update(frontend_libc=data["frontend_libc"])
    pnpm_report.update(
        source="https://registry.npmjs.org",
        live=pnpm_report["exit_status"] in (0, 1),
        retrieved_at=pnpm_report["ended_at"],
    )
    expected_count = 0
    try:
        lock = yaml.safe_load((root / "frontend/pnpm-lock.yaml").read_text())
        expected_count = len(lock["packages"])
        classify_scan_result(
            pnpm_report, pnpm_findings(read_json(directory / "pnpm-audit.json"), expected_count)
        )
        host_libc = run(["node", "-p", NODE_LIBC_PROBE], root)
        host_packages = read_json(directory / "pnpm-inventory.json")
        target_packages = read_json(candidate_path.parent / "frontend-packages.json")
        check_pnpm_lock(lock, host_packages, libc=host_libc)
        check_pnpm_lock(lock, target_packages, libc=data["frontend_libc"])
        if host_libc == data["frontend_libc"] and frontend_packages(
            host_packages
        ) != frontend_packages(target_packages):
            raise GateError("frontend build graph mismatch")
        inventory.update(host_libc=host_libc, frontend_libc=data["frontend_libc"])
        check_freshness(pnpm_report, started, datetime.now(UTC))
    except (GateError, BuildError, OSError, ValueError, KeyError, TypeError):
        pnpm_report["outcome"] = "FAIL"
        inventory["outcome"] = "FAIL"
    for signature in (signatures, target_signatures):
        try:
            check_pnpm_signatures(directory / signature["report"], expected_count)
        except (GateError, OSError):
            signature["outcome"] = "FAIL"
    trivy = toolchain["tools"]["trivy"]["version"]
    database = invoke(
        "trivy-db",
        [
            "trivy",
            "image",
            "--db-repository",
            "ghcr.io/aquasecurity/trivy-db:2",
            "--download-db-only",
        ],
        "trivy-db.txt",
        trivy,
    )
    try:
        metadata = read_json(directory / "trivy-cache" / "db" / "metadata.json")
        database.update(
            source="official Trivy vulnerability database",
            live=database["exit_status"] == 0,
            retrieved_at=metadata["DownloadedAt"],
            updated_at=metadata["UpdatedAt"],
            expires_at=metadata["NextUpdate"],
        )
        check_freshness(database, started, datetime.now(UTC))
        metadata_report = directory / "trivy-db-metadata.json"
        write_report(metadata_report, metadata)
        database.update(report=metadata_report.name, sha256=digest_file(metadata_report))
        database["outcome"] = "PASS"
    except (GateError, OSError, ValueError, KeyError, TypeError):
        database["outcome"] = "FAIL"
    for scope, module_dir in (
        ("go", root / "deploy/caddy"),
        ("gitleaks", root / "deploy/scanners/gitleaks"),
        ("trivy", root / "deploy/scanners/trivy"),
    ):
        go_scan = directory / f"{scope}-module-scan.json"
        record = invoke(
            f"scan-{scope}-modules",
            [
                "trivy",
                "fs",
                "--skip-db-update",
                "--scanners",
                "vuln",
                "--list-all-pkgs",
                "--exit-code",
                "1",
                "--format",
                "json",
                "--output",
                str(go_scan),
                str(module_dir),
            ],
            go_scan.name,
            trivy,
            output=True,
        )
        try:
            classify_scan_result(
                record,
                go_module_findings(read_json(go_scan), go_requirements(module_dir / "go.mod")),
            )
        except (GateError, BuildError, OSError, ValueError, KeyError, TypeError):
            record["outcome"] = "FAIL"
    for tool in ("uv", "pnpm"):
        cargo_scan = directory / f"{tool}-cargo-module-scan.json"
        module_dir = root / "deploy" / tool
        record = invoke(
            f"scan-{tool}-modules",
            [
                "trivy",
                "fs",
                "--skip-db-update",
                "--scanners",
                "vuln",
                "--list-all-pkgs",
                "--exit-code",
                "1",
                "--format",
                "json",
                "--output",
                str(cargo_scan),
                str(module_dir),
            ],
            cargo_scan.name,
            trivy,
            output=True,
        )
        try:
            classify_scan_result(
                record,
                cargo_module_findings(
                    read_json(cargo_scan), cargo_packages(module_dir / "Cargo.lock")
                ),
            )
        except (GateError, BuildError, OSError, ValueError, KeyError, TypeError):
            record["outcome"] = "FAIL"
    scanner_scan = directory / "scanner-binaries-scan.json"
    record = invoke(
        "scan-scanner-binaries",
        [
            "trivy",
            "rootfs",
            "--skip-db-update",
            "--scanners",
            "vuln",
            "--list-all-pkgs",
            "--exit-code",
            "1",
            "--format",
            "json",
            "--output",
            str(scanner_scan),
            str(scanner_dir),
        ],
        scanner_scan.name,
        trivy,
        output=True,
    )
    try:
        classify_scan_result(record, scanner_binary_findings(read_json(scanner_scan), root))
    except (GateError, OSError, ValueError, KeyError, TypeError):
        record["outcome"] = "FAIL"
    images = {f"base-{key}": value for key, value in data["base_images"].items()} | {
        f"stage-{key}": value for key, value in data["stages"].items()
    }
    for key, identifier in images.items():
        scan = directory / f"{key}-scan.json"
        invoke(
            f"scan-{key}",
            [
                "trivy",
                "image",
                "--image-src",
                "docker",
                "--skip-db-update",
                "--scanners",
                "vuln,secret",
                "--list-all-pkgs",
                "--exit-code",
                "1",
                "--exit-on-eol",
                "1",
                "--format",
                "json",
                "--output",
                str(scan),
                identifier,
            ],
            scan.name,
            trivy,
            output=True,
        )
        sbom = directory / f"{key}-sbom.json"
        invoke(
            f"sbom-{key}",
            [
                "trivy",
                "image",
                "--image-src",
                "docker",
                "--skip-db-update",
                "--format",
                "cyclonedx",
                "--output",
                str(sbom),
                identifier,
            ],
            sbom.name,
            trivy,
            output=True,
        )
        try:
            classify_scan_result(
                records[f"scan-{key}"], image_findings(read_json(scan), identifier)
            )
        except (GateError, OSError, ValueError, KeyError, TypeError):
            records[f"scan-{key}"]["outcome"] = "FAIL"
        try:
            check_sbom_report(read_json(sbom))
        except (GateError, OSError, ValueError, KeyError, TypeError):
            records[f"sbom-{key}"]["outcome"] = "FAIL"
    ended = datetime.now(UTC)
    write_report(
        directory / "audit-index.json",
        {
            "gate": gate,
            "candidate": candidate,
            "revision": data["revision"],
            "run_id": os.environ.get("GITHUB_RUN_ID"),
            "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
            "started_at": started.isoformat(),
            "ended_at": ended.isoformat(),
            "results": records,
        },
    )
    required = {
        "export-runtime",
        "export-dev",
        "python-runtime",
        "python-dev",
        "pnpm-audit",
        "pnpm-inventory",
        "pnpm-signatures",
        "pnpm-target-signatures",
        "trivy-db",
        "scan-go-modules",
        "scan-gitleaks-modules",
        "scan-trivy-modules",
        "scan-scanner-binaries",
        "scan-uv-modules",
        "scan-pnpm-modules",
    } | {f"{kind}-{key}" for kind in ("scan", "sbom") for key in images}
    if not required <= records.keys():
        raise GateError("required audit scope missing")
    for key in required:
        verify_audit_collection(records[key], directory, candidate)
        if key == "trivy-db" and records[key]["outcome"] != "PASS":
            raise GateError("vulnerability database retrieval failed")
    return any(record["outcome"] == "REVIEW_REQUIRED" for record in records.values())


def aggregate(candidate_path: Path, audit_dir: Path, review_dir: Path, gate: str) -> None:
    if review_dir.is_relative_to(Path.cwd()) or review_dir.stat().st_mode & 0o077:
        raise GateError("protected external review directory required")
    data, candidate = candidate_identity(Path.cwd(), candidate_path, inspect_images=False)
    index = read_json(audit_dir / "audit-index.json")
    if (
        index["gate"] != gate
        or index["candidate"] != candidate
        or index["revision"] != data["revision"]
    ):
        raise GateError("gate or candidate mismatch")
    if gate in {"G04", "G05"} and (
        not os.environ.get("GITHUB_RUN_ID")
        or index["run_id"] != os.environ.get("GITHUB_RUN_ID")
        or index["run_attempt"] != os.environ.get("GITHUB_RUN_ATTEMPT")
    ):
        raise GateError("fresh gate-run evidence required")
    started, ended = timestamp(index["started_at"]), timestamp(index["ended_at"])
    results = index["results"]
    image_keys = {f"base-{key}" for key in data["base_images"]} | {
        f"stage-{key}" for key in data["stages"]
    }
    required = {
        "export-runtime",
        "export-dev",
        "python-runtime",
        "python-dev",
        "pnpm-audit",
        "pnpm-inventory",
        "pnpm-signatures",
        "pnpm-target-signatures",
        "trivy-db",
        "scan-go-modules",
        "scan-gitleaks-modules",
        "scan-trivy-modules",
        "scan-scanner-binaries",
        "scan-uv-modules",
        "scan-pnpm-modules",
    } | {f"{kind}-{key}" for kind in ("scan", "sbom") for key in image_keys}
    if not required <= results.keys():
        raise GateError("required audit scope missing")
    for key in ("python-runtime", "python-dev", "pnpm-audit", "trivy-db"):
        check_freshness(results[key], started, ended)
        if "expires_at" in results[key] and timestamp(results[key]["expires_at"]) <= datetime.now(
            UTC
        ):
            raise GateError("advisory data expired before gate decision")
    reviews = read_json(review_dir / "review-index.json")
    if (
        reviews["gate"] != gate
        or reviews["candidate"] != candidate
        or reviews["revision"] != data["revision"]
    ):
        raise GateError("review candidate mismatch")
    if gate in {"G04", "G05"} and (
        reviews.get("gate_run_id") != index["run_id"]
        or reviews.get("gate_run_attempt") != index["run_attempt"]
    ):
        raise GateError("review gate-run mismatch")
    dispositions = reviews.get("audit_dispositions", {})
    pending = {key for key in required if results[key].get("outcome") == "REVIEW_REQUIRED"}
    if set(dispositions) != pending:
        raise GateError("review does not cover exactly the outstanding audit findings")
    for key in required:
        record = results[key]
        if record.get("scope") != key:
            raise GateError("audit scope identity mismatch")
        verify_audit_collection(record, audit_dir, candidate)
        if key in pending:
            verify_audit_dispositions(record, dispositions[key], review_dir, candidate)
    require_results(MANUAL_SCOPES, reviews["results"], candidate)
    for key in MANUAL_SCOPES:
        record = reviews["results"][key]
        if record.get("scope") != key:
            raise GateError("review scope identity mismatch")
        if not record.get("reviewer"):
            raise GateError("named reviewer evidence required")
        verify_record(record, review_dir, candidate)
        if key == "vendor-tool-advisories":
            check_freshness(record, started, datetime.now(UTC))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("audit", "aggregate"))
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--audit-dir", type=Path, required=True)
    parser.add_argument("--review-dir", type=Path)
    parser.add_argument("--gate", choices=("G03", "G04", "G05"), required=True)
    args = parser.parse_args()
    try:
        directory = args.audit_dir.resolve()
        if directory.is_relative_to(Path.cwd()) or directory.stat().st_mode & 0o077:
            raise GateError("restricted external evidence directory required")
        if args.operation == "audit":
            if any(directory.iterdir()):
                raise GateError("fresh empty evidence directory required")
            if audit(Path.cwd(), args.candidate.resolve(), directory, args.gate):
                print(
                    "Audit collection complete; finding-specific review required before the gate can pass"
                )
                return 0
        else:
            if args.review_dir is None:
                raise GateError("actual reviewed isolated candidate evidence required")
            aggregate(args.candidate.resolve(), directory, args.review_dir.resolve(), args.gate)
    except (GateError, BuildError, OSError, ValueError, KeyError, TypeError):
        print("Candidate verification blocked")
        return 1
    print("Requested candidate evidence verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
