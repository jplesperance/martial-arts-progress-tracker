"""Account key access only accepts the exact safe file shape."""

from pathlib import Path

import pytest

from martial_arts_tracker.config import ConfigError, read_account_key


def test_key_read_checks_metadata_before_use(tmp_path: Path) -> None:
    key = tmp_path / "key"
    key.write_bytes(b"k" * 32)
    key.chmod(0o400)
    assert read_account_key(key) == b"k" * 32
    key.chmod(0o600)
    with pytest.raises(ConfigError):
        read_account_key(key)
    key.chmod(0o400)
    alternate = tmp_path / "alternate"
    alternate.hardlink_to(key)
    with pytest.raises(ConfigError):
        read_account_key(key)
    alternate.unlink()
    alternate.symlink_to(key)
    with pytest.raises(ConfigError):
        read_account_key(alternate)
