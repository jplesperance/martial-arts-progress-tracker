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
    manifest["images"].pop("caddy")
    with pytest.raises(BuildError):
        image_references(manifest, dockerfile)
