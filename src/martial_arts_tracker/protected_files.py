"""Crash-safe publication for protected files on the approved Linux amd64 target."""

import ctypes
import errno
import os
from pathlib import Path

_AT_FDCWD = -100
_RENAME_NOREPLACE = 1
_SYS_RENAMEAT2_AMD64 = 316


def publish_exclusive(source: Path, destination: Path) -> None:
    """Move a staged file atomically without replacing an existing name."""
    library = ctypes.CDLL(None, use_errno=True)
    arguments = (
        _AT_FDCWD,
        os.fsencode(source),
        _AT_FDCWD,
        os.fsencode(destination),
        _RENAME_NOREPLACE,
    )
    if getattr(library, "renameat2", None) is not None:
        result = library.renameat2(*arguments)
    elif os.uname().sysname == "Linux" and os.uname().machine == "x86_64":
        # Use the approved Linux amd64 ABI if libc does not export renameat2.
        result = library.syscall(ctypes.c_long(_SYS_RENAMEAT2_AMD64), *arguments)
    else:
        raise OSError(errno.ENOSYS, "exclusive publication unsupported")
    if result != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))
