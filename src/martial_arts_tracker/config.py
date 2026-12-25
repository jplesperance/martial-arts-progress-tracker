"""Validated, explicit nonsecret application settings."""

import os
import re
import stat
from collections.abc import Mapping
from dataclasses import dataclass
from ipaddress import ip_address
from pathlib import Path
from typing import Final
from uuid import UUID

AUTHORITY = "tracker.home.arpa"
APPLICATION: Final = "Black Tiger Martial Arts Tracker"


class ConfigError(ValueError):
    """The operator configuration is unavailable or invalid."""


@dataclass(frozen=True)
class Config:
    data_dir: Path
    installation_id: str
    proxy_peer: str
    version: str
    key_file: Path | None = None

    def __post_init__(self) -> None:
        self.validate_directory()
        try:
            if str(UUID(self.installation_id)) != self.installation_id:
                raise ConfigError("invalid installation identity")
            address = ip_address(self.proxy_peer)
            if address.is_loopback or address.is_unspecified or address.is_multicast:
                raise ConfigError("invalid proxy identity")
        except ValueError as exc:
            raise ConfigError("invalid installation or proxy identity") from exc
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,79}", self.version):
            raise ConfigError("invalid build version")

    def validate_directory(self) -> None:
        """Require the approved, existing, app-owned protected directory."""
        try:
            if (
                not self.data_dir.is_absolute()
                or self.data_dir.resolve(strict=True) != self.data_dir
            ):
                raise ConfigError("invalid storage location")
            metadata = self.data_dir.stat()
            if (
                not stat.S_ISDIR(metadata.st_mode)
                or metadata.st_uid != os.geteuid()
                or stat.S_IMODE(metadata.st_mode) & 0o077
            ):
                raise ConfigError("invalid storage ownership or permissions")
        except OSError as exc:
            raise ConfigError("storage directory unavailable") from exc

    @property
    def database(self) -> Path:
        return self.data_dir / "tracker.sqlite3"

    def account_key(self) -> bytes:
        if self.key_file is None:
            raise ConfigError("account integrity key required")
        return read_account_key(self.key_file)

    @classmethod
    def from_mapping(cls, values: Mapping[str, str]) -> "Config":
        try:
            return cls(
                Path(values["R001_DATA_DIR"]),
                values["R001_INSTALLATION_ID"],
                values["R001_PROXY_PEER"],
                values["R001_BUILD_VERSION"],
                Path(values["R002_ACCOUNT_KEY_FILE"]),
            )
        except KeyError as exc:
            raise ConfigError("required configuration missing") from exc

    @classmethod
    def from_environment(cls) -> "Config":
        return cls.from_mapping(os.environ)


def read_account_key(path: Path) -> bytes:
    """Read a protected 32-byte account key or fail closed."""
    try:
        if not path.is_absolute() or path.resolve(strict=True) != path:
            raise ConfigError("invalid account key path")
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, "rb") as key_file:
            info = os.fstat(key_file.fileno())
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_nlink != 1
                or info.st_uid != os.geteuid()
                or stat.S_IMODE(info.st_mode) != 0o400
                or info.st_size != 32
            ):
                raise ConfigError("invalid account key metadata")
            key = key_file.read(33)
            if len(key) != 32:
                raise ConfigError("invalid account key length")
            return key
    except OSError as exc:
        raise ConfigError("account key unavailable") from exc
