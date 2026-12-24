import fcntl
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import restore_account_key as recovery
from scripts.restore_account_key import KeyRecoveryError, restore_key


def test_verification_precedes_publication_and_existing_copy_is_preserved(tmp_path: Path) -> None:
    keydir = tmp_path / "keys"
    keydir.mkdir(mode=0o700)
    data = tmp_path / "app"
    data.mkdir(mode=0o700)
    source = keydir / "recovery-copy"
    source.write_bytes(b"T" * 32)
    source.chmod(0o400)
    destination = keydir / "active-key"
    destination.write_bytes(b"damaged")

    with pytest.raises(KeyRecoveryError):
        restore_key(source, destination, data, lambda _: False, owner=tmp_path.stat().st_uid)
    assert destination.read_bytes() == b"damaged"

    def confirm(path: Path) -> bool:
        assert path.read_bytes() == b"T" * 32
        assert path.stat().st_mode & 0o777 == 0o400
        if path != destination:
            assert destination.read_bytes() == b"damaged"
        return True

    restore_key(source, destination, data, confirm, owner=tmp_path.stat().st_uid)
    assert destination.read_bytes() == source.read_bytes()
    assert destination.stat().st_nlink == 1
    assert not list(keydir.glob(".account-key-recover-*"))


def test_restore_rejects_unprotected_copy_and_storage_hazards(tmp_path: Path) -> None:
    keydir = tmp_path / "keys"
    keydir.mkdir(mode=0o700)
    data = tmp_path / "app"
    data.mkdir(mode=0o700)
    source, destination = keydir / "copy", keydir / "key"
    source.write_bytes(b"T" * 32)
    owner = tmp_path.stat().st_uid
    with pytest.raises(KeyRecoveryError, match="source and destination"):
        restore_key(source, source, data, lambda _: True, owner=owner)
    with pytest.raises(KeyRecoveryError, match="unprotected recovery copy"):
        restore_key(source, destination, data, lambda _: True, owner=owner)
    source.chmod(0o400)
    symlink = keydir / "alias"
    symlink.symlink_to(source)
    with pytest.raises(KeyRecoveryError, match="unprotected recovery copy"):
        restore_key(symlink, destination, data, lambda _: True, owner=owner)
    sidecar = data / "tracker.sqlite3-wal"
    sidecar.symlink_to(data / "missing")
    with pytest.raises(KeyRecoveryError, match="sidecars"):
        restore_key(source, destination, data, lambda _: True, owner=owner)
    sidecar.unlink()
    lock = data / ".maintenance.lock"
    with lock.open("rb") as held:
        fcntl.flock(held, fcntl.LOCK_SH | fcntl.LOCK_NB)
        with pytest.raises(BlockingIOError):
            restore_key(source, destination, data, lambda _: True, owner=owner)
    lock.chmod(0o644)
    with pytest.raises(KeyRecoveryError, match="invalid maintenance lock"):
        restore_key(source, destination, data, lambda _: True, owner=owner)
    assert not destination.exists()


def test_failed_revalidation_never_reports_recovery_success(tmp_path: Path) -> None:
    tmp_path.chmod(0o700)
    source, destination = tmp_path / "copy", tmp_path / "key"
    source.write_bytes(b"T" * 32)
    source.chmod(0o400)
    with pytest.raises(KeyRecoveryError, match="published key needs operator review"):
        restore_key(
            source,
            destination,
            tmp_path,
            lambda key: key != destination,
            owner=source.stat().st_uid,
        )
    assert destination.read_bytes() == source.read_bytes()
    assert not list(tmp_path.glob(".account-key-recover-*"))


def test_verifier_uses_exact_image_and_restricted_read_only_mounts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    key, data = tmp_path / "key", tmp_path / "store"
    image = "sha256:" + "f" * 64

    def run(command: list[str], **options: object) -> subprocess.CompletedProcess[str]:
        assert command[:4] == ["docker", "run", "--rm", "--pull=never"]
        assert {"--network=none", "--read-only", "--cap-drop=ALL", "--user=10001:10001"} <= set(
            command
        )
        assert f"type=bind,src={key},target=/run/r002-account-key,readonly" in command
        assert f"type=bind,src={data},target=/var/lib/martial-arts-tracker,readonly" in command
        assert command[-4:] == [image, "-B", "-c", recovery._PROBE]
        assert options == {
            "check": False,
            "timeout": 25,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(recovery.subprocess, "run", run)
    assert recovery._verify_image(key, data, image)
    with pytest.raises(KeyRecoveryError, match="unsupported bind mount"):
        recovery._verify_image(tmp_path / "key,readonly", data, image)
    with pytest.raises(KeyRecoveryError, match="invalid approved image"):
        recovery._verify_image(key, data, "latest")


def test_cli_uses_only_guard_configuration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    key, data, copy = tmp_path / "key", tmp_path / "store", tmp_path / "copy"
    image = "sha256:" + "f" * 64
    monkeypatch.setattr(sys, "argv", ["restore_account_key.py"])
    assert recovery.main() == 2
    monkeypatch.setattr(sys, "argv", ["restore_account_key.py", str(copy)])
    monkeypatch.delenv("R001_APP_DIR", raising=False)
    assert recovery.main() == 1
    monkeypatch.setenv("R001_APP_DIR", str(data))
    monkeypatch.setenv("R001_APP_IMAGE", image)
    monkeypatch.setenv("R002_ACCOUNT_KEY_FILE", str(key))
    assert recovery.main() == 1

    def verify(candidate: Path, storage: Path, approved_image: str) -> bool:
        assert (candidate, storage, approved_image) == (key, data, image)
        return True

    def restore(source, destination, storage, confirm):
        assert (source, destination, storage) == (copy, key, data)
        assert confirm(key)

    monkeypatch.setattr(recovery, "_verify_image", verify)
    monkeypatch.setattr(recovery, "restore_key", restore)
    assert recovery.main() == 0
