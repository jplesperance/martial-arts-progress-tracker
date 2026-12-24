import ctypes
import errno
from pathlib import Path
from types import SimpleNamespace

import pytest

from martial_arts_tracker import protected_files


def test_exclusive_publication_moves_name_without_second_hardlink(tmp_path: Path) -> None:
    source, destination = tmp_path / "staged", tmp_path / "destination"
    source.write_bytes(b"synthetic verified bytes")
    protected_files.publish_exclusive(source, destination)
    assert not source.exists()
    assert destination.stat().st_nlink == 1
    source.write_bytes(b"other")
    with pytest.raises(FileExistsError):
        protected_files.publish_exclusive(source, destination)
    assert source.read_bytes() == b"other"
    assert destination.read_bytes() == b"synthetic verified bytes"


def test_missing_libc_export_uses_approved_linux_abi(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    native = ctypes.CDLL(None, use_errno=True)
    monkeypatch.setattr(
        protected_files.ctypes,
        "CDLL",
        lambda *_args, **_kwargs: SimpleNamespace(syscall=native.syscall),
    )
    source, destination = tmp_path / "staged", tmp_path / "destination"
    source.write_bytes(b"synthetic")
    protected_files.publish_exclusive(source, destination)
    assert destination.read_bytes() == b"synthetic"
    assert not source.exists()
    monkeypatch.setattr(
        protected_files.os, "uname", lambda: SimpleNamespace(sysname="Linux", machine="aarch64")
    )
    with pytest.raises(OSError) as raised:
        protected_files.publish_exclusive(source, destination)
    assert raised.value.errno == errno.ENOSYS
