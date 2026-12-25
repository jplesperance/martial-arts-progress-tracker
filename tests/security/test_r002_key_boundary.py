"""The account key reader rejects unapproved paths and file identities."""

from pathlib import Path

import pytest

from martial_arts_tracker.config import ConfigError, read_account_key


def test_relative_missing_and_unexpected_sizes_are_unusable(tmp_path: Path) -> None:
    with pytest.raises(ConfigError):
        read_account_key(Path("relative"))
    with pytest.raises(ConfigError):
        read_account_key(tmp_path / "missing")
    key = tmp_path / "short"
    key.write_bytes(b"synthetic")
    key.chmod(0o400)
    with pytest.raises(ConfigError):
        read_account_key(key)
