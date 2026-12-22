"""T028/T032: read-only checks of an authorized disposable encrypted device."""

import os
import subprocess
from pathlib import Path

import pytest


@pytest.mark.e2e
def test_locked_disposable_device_is_luks_without_active_mapping() -> None:
    if os.environ.get("R001_TEST_DISPOSABLE_STORAGE") != "confirmed":
        pytest.fail("explicit isolated disposable storage authorization required")
    device = os.environ.get("R001_TEST_LUKS_DEVICE")
    mapping = os.environ.get("R001_TEST_LUKS_MAPPING")
    if not device or not mapping or not Path(device).is_block_device():
        pytest.fail("isolated LUKS block device and closed mapping required")
    assert Path(mapping).parent == Path("/dev/mapper")
    assert not Path(mapping).exists()
    result = subprocess.run(  # noqa: S603 - read-only isolated fixture check
        ["/usr/sbin/cryptsetup", "isLuks", "--type", "luks2", "--", device],
        capture_output=True,
        timeout=10,
    )
    assert result.returncode == 0
    if os.geteuid() != 0:
        pytest.fail("authorized operator device access required to distinguish unlock denial")
    denied = subprocess.run(  # noqa: S603 - synthetic wrong passphrase on isolated test device only
        ["/usr/sbin/cryptsetup", "open", "--test-passphrase", "--key-file", "-", "--", device],
        input=b"r001-deliberately-invalid-synthetic-passphrase",
        capture_output=True,
        timeout=30,
        env={**os.environ, "LC_ALL": "C"},
    )
    assert denied.returncode == 2 and b"No key available" in denied.stderr
    assert not Path(mapping).exists()
