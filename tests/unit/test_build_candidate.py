from pathlib import Path

import pytest

from scripts.build_candidate import BuildError, digest_file, verify_inputs


def test_input_inventory_detects_change(tmp_path: Path) -> None:
    path = tmp_path / "uv.lock"
    path.write_text("locked")
    inventory = {"uv.lock": digest_file(path)}
    verify_inputs(tmp_path, inventory)
    path.write_text("changed")
    with pytest.raises(BuildError):
        verify_inputs(tmp_path, inventory)
    path.unlink()
    with pytest.raises(BuildError):
        verify_inputs(tmp_path, inventory)


def test_input_inventory_rejects_escape(tmp_path: Path) -> None:
    with pytest.raises(BuildError):
        verify_inputs(tmp_path, {"../escape": "a" * 64})


def test_locked_frontend_graph_omission_and_unlocked_package_denied() -> None:
    from scripts.build_candidate import check_pnpm_lock

    lock = {
        "packages": {
            "a@1.0": {"resolution": {"integrity": "fixture"}},
            "optional@2.0": {"resolution": {"integrity": "fixture"}, "os": ["darwin"]},
        }
    }
    check_pnpm_lock(lock, [{"name": "a", "version": "1.0"}])
    with pytest.raises(BuildError):
        check_pnpm_lock(lock, [{"name": "a", "version": "2.0"}])
    with pytest.raises(BuildError):
        check_pnpm_lock(
            lock, [{"name": "a", "version": "1.0"}, {"name": "other", "version": "1.0"}]
        )


def test_image_id_rejects_wrong_platform(monkeypatch, tmp_path: Path) -> None:
    from scripts import build_candidate

    identifier = "sha256:" + "1" * 64
    monkeypatch.setattr(build_candidate, "run", lambda *args: identifier + " linux/arm64")
    with pytest.raises(BuildError):
        build_candidate.image_id(tmp_path, identifier)
    monkeypatch.setattr(build_candidate, "run", lambda *args: identifier + " linux/amd64")
    assert build_candidate.image_id(tmp_path, identifier) == identifier


def test_unpinned_dockerfile_and_missing_base_rejected() -> None:
    import json

    from scripts.build_candidate import image_references

    manifest = json.loads(Path("deploy/toolchain.lock.json").read_text())
    dockerfile = Path("Dockerfile").read_text()
    with pytest.raises(BuildError):
        image_references(
            manifest, dockerfile.replace(manifest["images"]["alpine"]["reference"], "node:latest")
        )
    manifest["images"].pop("alpine")
    with pytest.raises(BuildError):
        image_references(manifest, dockerfile)


def test_clean_candidate_build_records_all_stages_and_archives(tmp_path, monkeypatch) -> None:
    import json
    import sys

    from scripts import build_candidate as builder

    root = tmp_path / "source"
    for folder in ("frontend/scripts", "deploy/caddy", "deploy/uv", "deploy/pnpm"):
        (root / folder).mkdir(parents=True)
    manifest = json.loads(Path("deploy/toolchain.lock.json").read_text())
    manifest["bootstrap"]["python"]["version"] = sys.version.split()[0]
    (root / "deploy/toolchain.lock.json").write_text(json.dumps(manifest))
    (root / "Dockerfile").write_text(Path("Dockerfile").read_text())
    (root / "compose.yaml").write_text("services: {}")
    (root / "uv.lock").write_text("test fixture")
    (root / "frontend/pnpm-lock.yaml").write_text(
        'packages: {"example@1": {resolution: {integrity: fixture}}}'
    )
    (root / "frontend/scripts/installed-inventory.mjs").write_text("fixture")
    for name in ("Cargo.lock", "source.sha256", "rust-toolchain.sha256", "reqsign.patch"):
        (root / "deploy/uv" / name).write_text(Path("deploy/uv", name).read_text())
    (root / "deploy/pnpm/Cargo.lock").write_text(Path("deploy/pnpm/Cargo.lock").read_text())
    for scanner in ("trivy", "gitleaks"):
        (root / "deploy/scanners" / scanner).mkdir(parents=True)
        for name in ("go.mod", "go.sum", "linked-modules.txt"):
            source = Path("deploy/scanners", scanner, name)
            (root / source).write_text(source.read_text())
    host_uv = tmp_path / "uv-bin"
    host_uv.write_bytes(b"synthetic binary")
    host_hash = builder.digest_file(host_uv)
    for name in ("node", "pnpm"):
        manifest["bootstrap"][name]["executable_sha256"] = host_hash
        manifest["bootstrap"][name]["musl_executable_sha256"] = host_hash
    (root / "deploy/toolchain.lock.json").write_text(json.dumps(manifest))
    monkeypatch.setattr(builder.shutil, "which", lambda name: str(host_uv))
    for name in ("go.mod", "go.sum", "go-toolchain.sha256", "main.go"):
        (root / "deploy/caddy" / name).write_text(Path("deploy/caddy", name).read_text())
    corpus = root / builder.POLICY_LOOKUP_SOURCE
    corpus.parent.mkdir()
    corpus.write_bytes(Path(builder.POLICY_LOOKUP_SOURCE).read_bytes())
    inputs = {
        str(p.relative_to(root)): builder.digest_file(p) for p in root.rglob("*") if p.is_file()
    }
    revision = "a" * 40
    monkeypatch.setattr(builder, "clean_source", lambda path: (revision, inputs))
    monkeypatch.setattr(
        builder,
        "image_id",
        lambda root, reference: (
            "sha256:" + "2" * 64
            if reference.startswith("r001-candidate-proxy:")
            else "sha256:" + "1" * 64
        ),
    )
    commands = []

    def fake_run(args, cwd):
        assert cwd == root
        commands.append(args)
        if args == ["uv", "--version"]:
            return "uv " + manifest["bootstrap"]["uv"]["version"]
        if args == ["node", "--version"]:
            return "v" + manifest["bootstrap"]["node"]["version"]
        if args == ["pnpm", "--version"]:
            return manifest["bootstrap"]["pnpm"]["version"]
        if args[:2] == ["docker", "version"]:
            return "29.10.2"
        if args == ["docker", "buildx", "version"]:
            return "buildx fixture"
        if args[:3] == ["docker", "buildx", "build"]:
            assert "--no-cache" in args
            Path(args[args.index("--metadata-file") + 1]).write_text("{}")
        if args[:2] == ["docker", "run"]:
            assert "--network" in args and "none" in args and "--read-only" in args
            if "cat" in args and args[-1] == "/build/modules.txt":
                return "root\n" + "\n".join(
                    f"{name} {version}"
                    for name, version in builder.go_requirements(
                        root / "deploy/caddy/go.mod"
                    ).items()
                )
            if "cat" in args and args[-1] == "/build/binary-modules.txt":
                return f"/usr/local/bin/caddy: go{manifest['tools']['go']['version']}\n\tdep\tgithub.com/caddyserver/caddy/v2\tv2.11.9\th1:fixture"
            if "cat" in args and args[-1] == "/build/uv-modules.txt":
                return "uv v0.14.0\nrsa v0.10.0"
            if "sha256sum" in args:
                digest = (
                    builder.POLICY_LOOKUP_SHA256
                    if args[-1] == builder.POLICY_LOOKUP_RUNTIME
                    else host_hash
                )
                return digest + "  " + args[-1]
            if builder.NODE_LIBC_PROBE in args:
                return "musl"
            return (
                '[{"name":"example","version":"1"}]'
                if "/build/scripts/installed-inventory.mjs" in args
                else '{"example":"1"}'
            )
        if args[:2] == ["uv", "export"]:
            Path(args[args.index("-o") + 1]).write_text("example==1\n")
        if args[:2] == ["docker", "save"]:
            Path(args[args.index("--output") + 1]).write_bytes(b"synthetic image archive")
        return ""

    monkeypatch.setattr(builder, "run", fake_run)
    evidence = tmp_path / "evidence"
    evidence.mkdir(mode=0o700)
    result = builder.build(root, evidence)
    assert result["revision"] == revision
    assert result["frontend_libc"] == "musl"
    assert set(result["stages"]) == set(builder.BUILD_STAGES)
    assert set(result["base_images"]) == {"python", "alpine"}
    assert {"app.tar", "proxy.tar", "runtime-requirements.txt", "proxy-build.json"} <= result[
        "reports"
    ].keys()
    proxy_save = next(
        cmd for cmd in commands if cmd[:2] == ["docker", "save"] and cmd[-2].endswith("/proxy.tar")
    )
    assert proxy_save[-1] == result["stages"]["proxy"] != result["base_images"]["alpine"]
    assert len([cmd for cmd in commands if cmd[:3] == ["docker", "buildx", "build"]]) == 6
    for name, digest in result["reports"].items():
        assert digest_file(evidence / name) == digest

    # Independent preparations of the same source must retain distinct stage tags.
    first_builds = [cmd for cmd in commands if cmd[:3] == ["docker", "buildx", "build"]]
    first_tags = {cmd[cmd.index("--tag") + 1] for cmd in first_builds}
    for cmd in first_builds:
        target = cmd[cmd.index("--target") + 1]
        for dependency in builder.STAGE_DEPENDENCIES.get(target, ()):
            assert f"{dependency}=docker-image://{result['stage_tags'][dependency]}" in cmd
    commands.clear()
    repeat = tmp_path / "repeat"
    repeat.mkdir(mode=0o700)
    second = builder.build(root, repeat)
    second_builds = [cmd for cmd in commands if cmd[:3] == ["docker", "buildx", "build"]]
    second_tags = {cmd[cmd.index("--tag") + 1] for cmd in second_builds}
    assert len(first_tags) == len(second_tags) == 6
    assert first_tags.isdisjoint(second_tags)
    assert set(result["stage_tags"].values()) == first_tags
    assert set(second["stage_tags"].values()) == second_tags
    assert second["revision"] == result["revision"]
    assert second["inputs"] == result["inputs"]


def test_locked_frontend_graph_selects_native_libc_variant() -> None:
    from scripts.build_candidate import check_pnpm_lock

    lock = {
        "packages": {
            "common@1": {"resolution": {"integrity": "fixture"}},
            "native-gnu@2": {
                "resolution": {"integrity": "fixture"},
                "os": ["linux"],
                "cpu": ["x64"],
                "libc": ["glibc"],
            },
            "native-musl@2": {
                "resolution": {"integrity": "fixture"},
                "os": ["linux"],
                "cpu": ["x64"],
                "libc": ["musl"],
            },
        }
    }
    glibc = [{"name": "common", "version": "1"}, {"name": "native-gnu", "version": "2"}]
    musl = [{"name": "common", "version": "1"}, {"name": "native-musl", "version": "2"}]
    check_pnpm_lock(lock, glibc, libc="glibc")
    check_pnpm_lock(lock, musl, libc="musl")
    for packages, libc in (
        (glibc, "musl"),
        (musl, "glibc"),
        (musl, "unknown"),
        (glibc + [musl[1]], "musl"),
    ):
        with pytest.raises(BuildError):
            check_pnpm_lock(lock, packages, libc=libc)


def test_go_proxy_inventory_requires_pinned_modules_and_toolchain(tmp_path: Path) -> None:
    from scripts.build_candidate import check_go_inventory, go_requirements

    root = tmp_path / "source"
    lock = root / "deploy/caddy/go.mod"
    lock.parent.mkdir(parents=True)
    lock.write_text("module root\nrequire github.com/caddyserver/caddy/v2 v2.11.9\n")
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    modules = evidence / "proxy-modules.txt"
    binary = evidence / "proxy-binary-modules.txt"
    modules.write_text("root\ngithub.com/caddyserver/caddy/v2 v2.11.9\n")
    binary.write_text(
        "/usr/local/bin/caddy: go1.27.5\n\tdep\tgithub.com/caddyserver/caddy/v2\tv2.11.9\th1:fixture\n"
    )
    check_go_inventory(root, evidence, "1.27.5")
    with pytest.raises(BuildError):
        check_go_inventory(root, evidence, "1.27.3")
    modules.write_text("root\ngithub.com/caddyserver/caddy/v2 v2.11.8\n")
    with pytest.raises(BuildError):
        check_go_inventory(root, evidence, "1.27.5")
    modules.write_text("root\ngithub.com/caddyserver/caddy/v2 v2.11.9\n")
    binary.write_text(
        "/usr/local/bin/caddy: go1.27.5\n\tdep\tgithub.com/caddyserver/caddy/v2\tv2.11.8\th1:fixture\n"
    )
    with pytest.raises(BuildError):
        check_go_inventory(root, evidence, "1.27.5")
    lock.write_text(
        "module root\nrequire github.com/caddyserver/caddy/v2 v2.11.9\nreplace github.com/caddyserver/caddy/v2 => ../local\n"
    )
    with pytest.raises(BuildError):
        go_requirements(lock)
    lock.write_text("module root\n")
    with pytest.raises(BuildError):
        go_requirements(lock)


def test_uv_inventory_rejects_missing_or_unlocked_rsa(tmp_path: Path) -> None:
    from scripts.build_candidate import check_uv_inventory

    root = tmp_path / "source"
    lock = root / "deploy/uv/Cargo.lock"
    lock.parent.mkdir(parents=True)
    lock.write_text(
        '[[package]]\nname="uv"\nversion="0.14.0"\n[[package]]\nname="rsa"\nversion="0.10.0"\n'
    )
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    inventory = evidence / "uv-modules.txt"
    inventory.write_text("uv v0.14.0\nrsa v0.10.0\n")
    check_uv_inventory(root, evidence)
    inventory.write_text("uv v0.14.0\nrsa v0.9.10\n")
    with pytest.raises(BuildError):
        check_uv_inventory(root, evidence)


def test_installed_r002_password_policy_identity_is_enforced() -> None:
    from martial_arts_tracker.password_policy import ARTIFACT_SHA256
    from scripts.build_candidate import verify_password_policy_digest

    verify_password_policy_digest(ARTIFACT_SHA256)
    with pytest.raises(BuildError, match="password policy"):
        verify_password_policy_digest("0" * 64)
