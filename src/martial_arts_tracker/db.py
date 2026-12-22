"""Explicit SQLite storage lifecycle with fail-closed readiness."""

import fcntl
import hashlib
import os
import re
import shutil
import sqlite3
import stat
import tempfile
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote

from alembic import command
from alembic.config import Config as AlembicConfig
from sqlalchemy import (
    CheckConstraint,
    Column,
    Integer,
    MetaData,
    Table,
    Text,
    create_engine,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import NullPool

from martial_arts_tracker.config import Config, ConfigError

REVISION = "0001_foundation"
METADATA = MetaData()
INSTALLATION = Table(
    "installation",
    METADATA,
    Column("singleton_id", Integer, primary_key=True),
    Column("installation_id", Text, unique=True, nullable=False),
    Column("initialized_at", Text, nullable=False),
    CheckConstraint("singleton_id = 1", name="ck_installation_singleton"),
)
# Alembic owns this table. Do not include it in autogenerate metadata.
EXPECTED_TABLES = {"installation", "alembic_version"}


class StorageError(RuntimeError):
    """The configured storage cannot be used safely."""


class ConflictError(StorageError):
    """A storage or maintenance operation conflicts with existing state."""


def _validate_file(path: Path) -> None:
    try:
        info = path.lstat()
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) & 0o077
            or info.st_nlink != 1
        ):
            raise StorageError("invalid storage file")
    except OSError as exc:
        raise StorageError("storage file unavailable") from exc


def open_existing(path: Path, *, read_only: bool = False) -> sqlite3.Connection:
    """Open an existing protected file with bounded SQLite settings."""
    _validate_file(path)
    mode = "ro" if read_only else "rw"
    try:
        conn = sqlite3.connect(
            f"file:{quote(str(path), safe='/')}?mode={mode}", uri=True, timeout=2
        )
        try:
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA busy_timeout=2000")
            conn.execute("PRAGMA synchronous=FULL")
            if conn.execute("PRAGMA journal_mode").fetchone()[0] != "delete":
                raise StorageError("unexpected database journal mode")
        except (sqlite3.Error, StorageError):
            conn.close()
            raise
        return conn
    except sqlite3.Error as exc:
        raise StorageError("database unavailable") from exc


def _validate_schema(conn: sqlite3.Connection, identity: str) -> None:
    if conn.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
        raise StorageError("database integrity failure")
    columns = conn.execute("PRAGMA table_info(installation)").fetchall()
    expected = [
        ("singleton_id", "INTEGER", 1),
        ("installation_id", "TEXT", 0),
        ("initialized_at", "TEXT", 0),
    ]
    if [(r[1], r[2], r[5]) for r in columns] != expected or any(not r[3] for r in columns[1:]):
        raise StorageError("invalid installation schema")
    versions = conn.execute("PRAGMA table_info(alembic_version)").fetchall()
    if len(versions) != 1 or (versions[0][1], versions[0][2], versions[0][3], versions[0][5]) != (
        "version_num",
        "VARCHAR(32)",
        1,
        1,
    ):
        raise StorageError("invalid version schema")
    ddl = conn.execute(
        "SELECT sql FROM sqlite_schema WHERE type = 'table' AND name = ?", ("installation",)
    ).fetchone()
    if not ddl or not re.search(r"CHECK\s*\(\s*singleton_id\s*=\s*1\s*\)", ddl[0], re.I):
        raise StorageError("missing singleton constraint")
    indexes = conn.execute("PRAGMA index_list(installation)").fetchall()
    if not any(
        index[2]
        and not index[4]
        and conn.execute("SELECT name FROM pragma_index_info(?)", (index[1],)).fetchall()
        == [("installation_id",)]
        for index in indexes
    ):
        raise StorageError("missing installation uniqueness")
    if conn.execute("SELECT version_num FROM alembic_version").fetchall() != [(REVISION,)]:
        raise StorageError("incompatible database revision")
    rows = conn.execute(
        "SELECT singleton_id, installation_id, initialized_at FROM installation"
    ).fetchall()
    if len(rows) != 1 or rows[0][:2] != (1, identity):
        raise StorageError("unexpected installation identity")
    try:
        timestamp = datetime.fromisoformat(rows[0][2])
        if timestamp.utcoffset() != UTC.utcoffset(timestamp):
            raise ValueError("non-UTC timestamp")
    except (TypeError, ValueError) as exc:
        raise StorageError("invalid installation timestamp") from exc


def validate_store(config: Config) -> None:
    """Validate required schema and identity without creating/replacing data."""
    try:
        config.validate_directory()
        with closing(open_existing(config.database, read_only=True)) as conn:
            _validate_schema(conn, config.installation_id)
    except (sqlite3.Error, ConfigError) as exc:
        raise StorageError("storage validation failed") from exc


@contextmanager
def maintenance_lock(directory: Path) -> Iterator[None]:
    """Serialize local maintenance and fail rather than waiting indefinitely."""
    fd: int | None = None
    try:
        fd = os.open(directory / ".maintenance.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise StorageError("invalid maintenance lock")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ConflictError("maintenance in progress") from exc
        yield
    except OSError as exc:
        raise StorageError("maintenance unavailable") from exc
    finally:
        if fd is not None:
            os.close(fd)


def _create_schema(path: Path, identity: str) -> None:
    engine = create_engine("sqlite://", creator=lambda: open_existing(path), poolclass=NullPool)
    try:
        root = Path(__file__).resolve().parents[2]
        migration = AlembicConfig(str(root / "alembic.ini"))
        migration.set_main_option("script_location", str(root / "migrations"))
        with engine.begin() as conn:
            migration.attributes["connection"] = conn
            command.upgrade(migration, REVISION)
            conn.execute(
                INSTALLATION.insert().values(
                    singleton_id=1,
                    installation_id=identity,
                    initialized_at=datetime.now(UTC).isoformat(),
                )
            )
    finally:
        engine.dispose()


def _publish(stage: Path, destination: Path) -> None:
    with stage.open("rb") as handle:
        os.fsync(handle.fileno())
    try:
        os.link(stage, destination, follow_symlinks=False)
    except FileExistsError as exc:
        raise ConflictError("database already exists") from exc
    stage.unlink()
    fd = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def initialize(config: Config) -> None:
    """Build and verify a staged store, then publish atomically without overwriting."""
    config.validate_directory()
    with maintenance_lock(config.data_dir):
        if os.path.lexists(config.database):
            raise ConflictError("database already exists")
        fd, filename = tempfile.mkstemp(prefix=".init-", dir=config.data_dir)
        os.close(fd)
        stage = Path(filename)
        try:
            _create_schema(stage, config.installation_id)
            with closing(open_existing(stage)) as conn:
                _validate_schema(conn, config.installation_id)
            _publish(stage, config.database)
        except (OSError, SQLAlchemyError, sqlite3.Error) as exc:
            raise StorageError("database initialization failed") from exc
        finally:
            stage.unlink(missing_ok=True)


def _upgrade(path: Path) -> None:
    engine = create_engine("sqlite://", creator=lambda: open_existing(path), poolclass=NullPool)
    try:
        root = Path(__file__).resolve().parents[2]
        migration = AlembicConfig(str(root / "alembic.ini"))
        migration.set_main_option("script_location", str(root / "migrations"))
        with engine.begin() as connection:
            migration.attributes["connection"] = connection
            command.upgrade(migration, REVISION)
    finally:
        engine.dispose()


def _sync_directory(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def migrate(config: Config) -> Path:
    """Verify the only supported R001 revision and stage changes away from the live store."""
    config.validate_directory()
    with maintenance_lock(config.data_dir):
        recovery: Path | None = None
        stage: Path | None = None
        recovery_verified = False
        try:
            with closing(open_existing(config.database)) as source:
                source.execute("BEGIN IMMEDIATE")
                _validate_schema(source, config.installation_id)
                fd, name = tempfile.mkstemp(prefix=".pre-migrate-", dir=config.data_dir)
                os.close(fd)
                recovery = Path(name)
                shutil.copyfile(config.database, recovery)
                source.rollback()
            with closing(open_existing(recovery, read_only=True)) as copy:
                _validate_schema(copy, config.installation_id)
            with recovery.open("rb") as handle:
                os.fsync(handle.fileno())
            _sync_directory(config.data_dir)
            recovery_verified = True

            fd, name = tempfile.mkstemp(prefix=".migration-", dir=config.data_dir)
            os.close(fd)
            stage = Path(name)
            shutil.copyfile(recovery, stage)
            _upgrade(stage)
            with closing(open_existing(stage, read_only=True)) as candidate:
                _validate_schema(candidate, config.installation_id)
            # R001 supports only head-to-head verification. No production schema change
            # exists yet, so the original store remains the verified compatible copy.
            with stage.open("rb") as changed, recovery.open("rb") as original:
                if (
                    hashlib.file_digest(changed, "sha256").digest()
                    != hashlib.file_digest(original, "sha256").digest()
                ):
                    raise StorageError("unexpected changes to current revision")
            return recovery
        except (OSError, SQLAlchemyError, sqlite3.Error) as exc:
            raise StorageError("migration failed") from exc
        finally:
            if recovery is not None and not recovery_verified:
                recovery.unlink(missing_ok=True)
            if stage is not None:
                stage.unlink(missing_ok=True)


def restore_recovery(config: Config, name: str) -> Path | None:
    """Explicit local recovery of a compatible pre-migration copy while stopped."""
    if not re.fullmatch(r"\.pre-migrate-[A-Za-z0-9_]+", name):
        raise StorageError("invalid recovery copy name")
    config.validate_directory()
    with maintenance_lock(config.data_dir):
        recovery = config.data_dir / name
        exists = os.path.lexists(config.database)
        if exists:
            _validate_file(config.database)
        if any(
            os.path.lexists(f"{config.database}{suffix}") for suffix in ("-journal", "-wal", "-shm")
        ):
            raise StorageError("storage sidecars require operator review")
        stage: Path | None = None
        damaged: Path | None = None
        preserved = False
        try:
            with closing(open_existing(recovery, read_only=True)) as source:
                _validate_schema(source, config.installation_id)
            fd, filename = tempfile.mkstemp(prefix=".restore-", dir=config.data_dir)
            os.close(fd)
            stage = Path(filename)
            shutil.copyfile(recovery, stage)
            with closing(open_existing(stage, read_only=True)) as candidate:
                _validate_schema(candidate, config.installation_id)
            if exists:
                fd, filename = tempfile.mkstemp(prefix=".failed-store-", dir=config.data_dir)
                os.close(fd)
                damaged = Path(filename)
                shutil.copyfile(config.database, damaged)
                for path in (damaged, stage):
                    with path.open("rb") as handle:
                        os.fsync(handle.fileno())
                _sync_directory(config.data_dir)
                preserved = True
                os.replace(stage, config.database)
                _sync_directory(config.data_dir)
            else:
                _publish(stage, config.database)
            validate_store(config)
            return damaged
        except (OSError, sqlite3.Error) as exc:
            raise StorageError("recovery failed") from exc
        finally:
            if stage is not None:
                stage.unlink(missing_ok=True)
            if damaged is not None and not preserved:
                damaged.unlink(missing_ok=True)
