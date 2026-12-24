"""Restore a trusted copy of the same R002 key from the stopped-service guard."""

import fcntl
import os
import re
import stat
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

SERVICE_ID = 10001
_SAFE_MOUNT = re.compile(r"^/[A-Za-z0-9_./@+-]+$")
_PROBE = """
from martial_arts_tracker.config import Config, ConfigError
from martial_arts_tracker.db import StorageError, validate_store
try:
    validate_store(Config.from_environment(), allow_pending_recovery=True)
except (ConfigError, OSError, StorageError, ValueError):
    raise SystemExit(1)
"""


class KeyRecoveryError(ValueError):
    """The staged copy cannot safely be published or relied on."""


@contextmanager
def exclusive(data_dir: Path, owner: int) -> Iterator[None]:
    location = data_dir / ".maintenance.lock"
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
    try:
        lock = os.open(location, flags | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        lock = os.open(location, flags)
    else:
        if os.fstat(lock).st_uid != owner:
            try:
                os.fchown(lock, owner, owner)
            except OSError:
                os.close(lock)
                raise
    try:
        info = os.fstat(lock)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != owner
            or stat.S_IMODE(info.st_mode) != 0o600
            or info.st_nlink != 1
        ):
            raise KeyRecoveryError("invalid maintenance lock")
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(lock)


def _read_copy(path: Path) -> bytes:
    if (
        path.resolve(strict=True) != path
        or path.parent.stat().st_uid != os.geteuid()
        or stat.S_IMODE(path.parent.stat().st_mode) != 0o700
    ):
        raise KeyRecoveryError("unprotected recovery copy")
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(handle.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or stat.S_IMODE(info.st_mode) != 0o400
            or info.st_uid != os.geteuid()
            or info.st_nlink != 1
            or info.st_size != 32
        ):
            raise KeyRecoveryError("unprotected recovery copy")
        key = handle.read(33)
        if len(key) != 32:
            raise KeyRecoveryError("invalid recovery copy length")
        return key


def restore_key(
    source: Path,
    destination: Path,
    data_dir: Path,
    verify: Callable[[Path], bool],
    *,
    owner: int = SERVICE_ID,
) -> None:
    if source == destination:
        raise KeyRecoveryError("source and destination must differ")
    key = _read_copy(source)
    with exclusive(data_dir, owner):
        if any(
            os.path.lexists(data_dir / f"tracker.sqlite3{ext}")
            for ext in ("-journal", "-wal", "-shm")
        ):
            raise KeyRecoveryError("storage sidecars require operator review")
        stage: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix=".account-key-recover-", dir=destination.parent, delete=False
            ) as out:
                stage = Path(out.name)
                out.write(key)
                out.flush()
                if os.fstat(out.fileno()).st_uid != owner:
                    os.fchown(out.fileno(), owner, owner)
                os.fchmod(out.fileno(), 0o400)
                os.fsync(out.fileno())
            if not verify(stage):
                raise KeyRecoveryError("staged key does not authenticate current storage")
            os.replace(stage, destination)
            stage = None
            directory = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
            if not verify(destination):
                raise KeyRecoveryError("published key needs operator review")
        finally:
            if stage is not None:
                stage.unlink(missing_ok=True)


def _verify_image(key: Path, data_dir: Path, image: str) -> bool:
    if not all(_SAFE_MOUNT.fullmatch(str(path)) for path in (key, data_dir)):
        raise KeyRecoveryError("unsupported bind mount path")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise KeyRecoveryError("invalid approved image identity")
    command = [
        "docker",
        "run",
        "--rm",
        "--pull=never",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=10001:10001",
        "--mount",
        f"type=bind,src={data_dir},target=/var/lib/martial-arts-tracker,readonly",
        "--mount",
        f"type=bind,src={key},target=/run/r002-account-key,readonly",
        "--env",
        "R001_DATA_DIR=/var/lib/martial-arts-tracker",
        "--env",
        "R002_ACCOUNT_KEY_FILE=/run/r002-account-key",
        "--env",
        "R001_INSTALLATION_ID",
        "--env",
        "R001_PROXY_PEER",
        "--entrypoint",
        "/app/.venv/bin/python",
        image,
        "-B",
        "-c",
        _PROBE,
    ]
    result = subprocess.run(  # noqa: S603 - fixed verifier argv and validated mount paths
        command, check=False, timeout=25, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    return result.returncode == 0


def main() -> int:
    if len(sys.argv) != 2:
        return 2
    try:
        data_dir = Path(os.environ["R001_APP_DIR"])
        image = os.environ["R001_APP_IMAGE"]
        destination = Path(os.environ["R002_ACCOUNT_KEY_FILE"])
        restore_key(
            Path(sys.argv[1]),
            destination,
            data_dir,
            lambda key: _verify_image(key, data_dir, image),
        )
    except (OSError, KeyError, KeyRecoveryError, subprocess.SubprocessError):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
