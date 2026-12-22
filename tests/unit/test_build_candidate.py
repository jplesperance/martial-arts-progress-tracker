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
    from scripts.build_candidate import check_npm_lock

    lock = {
        "packages": {
            "": {},
            "node_modules/a": {"version": "1.0"},
            "node_modules/optional": {"version": "2.0", "optional": True, "os": ["darwin"]},
        }
    }
    check_npm_lock(lock, {"dependencies": {"a": {"version": "1.0"}, "optional": {}}})
    with pytest.raises(BuildError):
        check_npm_lock(lock, {"dependencies": {"a": {"version": "2.0"}}})
    with pytest.raises(BuildError):
        check_npm_lock(
            lock, {"dependencies": {"a": {"version": "1.0"}, "other": {"version": "1.0"}}}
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
            manifest, dockerfile.replace(manifest["images"]["node"]["reference"], "node:latest")
        )
    manifest["images"].pop("alpine")
    with pytest.raises(BuildError):
        image_references(manifest, dockerfile)


def test_clean_candidate_build_records_all_stages_and_archives(tmp_path, monkeypatch) -> None:
    import json
    import sys

    from scripts import build_candidate as builder

    root = tmp_path / "source"
    for folder in ("frontend", "deploy/caddy"):
        (root / folder).mkdir(parents=True)
    manifest = json.loads(Path("deploy/toolchain.lock.json").read_text())
    manifest["bootstrap"]["python"]["version"] = sys.version.split()[0]
    (root / "deploy/toolchain.lock.json").write_text(json.dumps(manifest))
    (root / "Dockerfile").write_text(Path("Dockerfile").read_text())
    (root / "compose.yaml").write_text("services: {}")
    (root / "uv.lock").write_text("test fixture")
    (root / "frontend/package-lock.json").write_text(
        '{"packages":{"":{},"node_modules/example":{"version":"1"}}}'
    )
    for name in ("go.mod", "go.sum", "go-toolchain.sha256", "main.go"):
        (root / "deploy/caddy" / name).write_text(Path("deploy/caddy", name).read_text())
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
            if "sha256sum" in args:
                return "a" * 64 + "  " + args[-1]
            if builder.NODE_LIBC_PROBE in args:
                return "musl"
            return (
                '{"dependencies":{"example":{"version":"1"}}}'
                if "npm" in args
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
    assert set(result["base_images"]) == {"python", "node", "uv", "alpine"}
    assert {"app.tar", "proxy.tar", "runtime-requirements.txt", "proxy-build.json"} <= result[
        "reports"
    ].keys()
    proxy_save = next(
        cmd for cmd in commands if cmd[:2] == ["docker", "save"] and cmd[-2].endswith("/proxy.tar")
    )
    assert proxy_save[-1] == result["stages"]["proxy"] != result["base_images"]["alpine"]
    assert len([cmd for cmd in commands if cmd[:3] == ["docker", "buildx", "build"]]) == 5
    for name, digest in result["reports"].items():
        assert digest_file(evidence / name) == digest

    # Independent preparations of the same source must retain distinct stage tags.
    first_builds = [cmd for cmd in commands if cmd[:3] == ["docker", "buildx", "build"]]
    first_tags = {cmd[cmd.index("--tag") + 1] for cmd in first_builds}
    commands.clear()
    repeat = tmp_path / "repeat"
    repeat.mkdir(mode=0o700)
    second = builder.build(root, repeat)
    second_builds = [cmd for cmd in commands if cmd[:3] == ["docker", "buildx", "build"]]
    second_tags = {cmd[cmd.index("--tag") + 1] for cmd in second_builds}
    assert len(first_tags) == len(second_tags) == 5
    assert first_tags.isdisjoint(second_tags)
    assert set(result["stage_tags"].values()) == first_tags
    assert set(second["stage_tags"].values()) == second_tags
    assert second["revision"] == result["revision"]
    assert second["inputs"] == result["inputs"]


def test_locked_frontend_graph_selects_native_libc_variant() -> None:
    from scripts.build_candidate import check_npm_lock

    lock = {
        "packages": {
            "": {},
            "node_modules/common": {"version": "1"},
            "node_modules/native-gnu": {
                "version": "2",
                "optional": True,
                "os": ["linux"],
                "cpu": ["x64"],
                "libc": ["glibc"],
            },
            "node_modules/native-musl": {
                "version": "2",
                "optional": True,
                "os": ["linux"],
                "cpu": ["x64"],
                "libc": ["musl"],
            },
        }
    }
    glibc = {"dependencies": {"common": {"version": "1"}, "native-gnu": {"version": "2"}}}
    musl = {"dependencies": {"common": {"version": "1"}, "native-musl": {"version": "2"}}}
    check_npm_lock(lock, glibc, libc="glibc")
    check_npm_lock(lock, musl, libc="musl")
    with pytest.raises(BuildError):
        check_npm_lock(lock, glibc, libc="musl")
    with pytest.raises(BuildError):
        check_npm_lock(lock, musl, libc="glibc")
    with pytest.raises(BuildError):
        check_npm_lock(lock, musl, libc="unknown")
    both = {"dependencies": {**glibc["dependencies"], **musl["dependencies"]}}
    with pytest.raises(BuildError):
        check_npm_lock(lock, both, libc="musl")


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
