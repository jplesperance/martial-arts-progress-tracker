"""T028 local corruption and ownership checks; host checks run in T032."""

import os
import pwd
import subprocess
from contextlib import closing
from pathlib import Path

import pytest

from martial_arts_tracker.db import StorageError, open_existing, validate_store


def test_corrupted_store_rejected_without_recreation(app_config) -> None:
    app_config.database.write_bytes(b"synthetic controlled corruption")
    damaged = app_config.database.read_bytes()
    with pytest.raises(StorageError):
        validate_store(app_config)
    assert app_config.database.read_bytes() == damaged


def test_linked_or_public_database_rejected(app_config) -> None:
    alias = app_config.data_dir / "alias"
    alias.hardlink_to(app_config.database)
    with pytest.raises(StorageError):
        validate_store(app_config)
    alias.unlink()
    app_config.database.chmod(0o644)
    with pytest.raises(StorageError):
        validate_store(app_config)
    app_config.database.chmod(0o600)
    with closing(open_existing(app_config.database, read_only=True)) as connection:
        assert connection.execute("PRAGMA quick_check").fetchall() == [("ok",)]


@pytest.mark.e2e
def test_unprivileged_host_user_cannot_read_isolated_store_or_keys() -> None:
    if os.environ.get("R001_TEST_DISPOSABLE_STORAGE") != "confirmed" or os.geteuid() != 0:
        pytest.fail("authorized disposable mounted profile and operator required")
    expected_uid = pwd.getpwnam("nobody").pw_uid
    identity = subprocess.run(  # noqa: S603 - read-only check of isolated unprivileged identity
        ["/usr/sbin/runuser", "-u", "nobody", "--", "/usr/bin/id", "-u"],
        capture_output=True,
        timeout=5,
    )
    assert identity.returncode == 0 and int(identity.stdout) == expected_uid != 0
    paths = {
        "R001_TEST_APP_DIR": ("tracker.sqlite3",),
        "R001_TEST_APP_TLS_DIR": ("server.key", "probe.key"),
        "R001_TEST_PROXY_TLS_DIR": ("proxy.key",),
    }
    for setting, files in paths.items():
        directory = Path(os.environ[setting])
        assert directory.is_absolute() and directory.resolve(strict=True) == directory
        assert directory.stat().st_mode & 0o777 == 0o700
        for name in files:
            path = directory / name
            assert path.is_file() and not path.is_symlink()
            assert path.stat().st_mode & 0o777 == 0o600
            result = subprocess.run(  # noqa: S603 - read-only check using an unprivileged isolated host account
                ["/usr/sbin/runuser", "-u", "nobody", "--", "/usr/bin/test", "-r", str(path)],
                capture_output=True,
                timeout=5,
            )
            assert result.returncode == 1 and not result.stderr
