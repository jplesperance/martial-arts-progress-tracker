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
from contextlib import AbstractContextManager, closing, contextmanager
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote

from alembic import command
from alembic.config import Config as AlembicConfig
from sqlalchemy import (
    CheckConstraint,
    Column,
    Integer,
    LargeBinary,
    MetaData,
    Table,
    Text,
    create_engine,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import NullPool

from martial_arts_tracker.accounts import (
    AccountStateError,
    Manifest,
    decode_manifest,
    encode_manifest,
)
from martial_arts_tracker.config import Config, ConfigError
from martial_arts_tracker.protected_files import publish_exclusive

FOUNDATION_REVISION = "0001_foundation"
REVISION = "0002_local_accounts"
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
ACCOUNT_STATE = Table(
    "account_state",
    METADATA,
    Column("singleton_id", Integer, primary_key=True),
    Column("format_version", Integer, nullable=False),
    Column("payload", LargeBinary, nullable=False),
    Column("mac", LargeBinary, nullable=False),
    CheckConstraint("singleton_id = 1", name="ck_account_state_singleton"),
    CheckConstraint("format_version = 1", name="ck_account_state_version"),
    CheckConstraint("length(payload) BETWEEN 1 AND 16384", name="ck_account_state_payload"),
    CheckConstraint("length(mac) = 32", name="ck_account_state_mac"),
)
FOUNDATION_TABLES = {"installation", "alembic_version"}
EXPECTED_TABLES = FOUNDATION_TABLES | {"account_state"}


class StorageError(RuntimeError):
    """The configured storage cannot be used safely."""


class AccountIntegrityError(StorageError):
    """The account manifest or its binding to the protected key is invalid."""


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


def _validate_schema(conn: sqlite3.Connection, identity: str, *, revision: str = REVISION) -> None:
    if conn.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
        raise AccountIntegrityError("database integrity failure")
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
    if conn.execute("SELECT version_num FROM alembic_version").fetchall() != [(revision,)]:
        raise StorageError("incompatible database revision")
    expected_tables = EXPECTED_TABLES if revision == REVISION else FOUNDATION_TABLES
    inventory = conn.execute(
        "SELECT type, name FROM sqlite_schema "
        "WHERE name NOT GLOB 'sqlite_*' AND (type != 'index' OR coalesce(sql, '') != '') LIMIT 16"
    ).fetchall()
    if revision == REVISION and ("table", "account_state") not in inventory:
        raise AccountIntegrityError("account state table is missing")
    if set(inventory) != {("table", name) for name in expected_tables}:
        raise StorageError("unexpected schema objects")
    if revision == REVISION:
        _validate_account_schema(conn)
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


def _validate_account_schema(conn: sqlite3.Connection) -> None:
    columns = conn.execute("PRAGMA table_info(account_state)").fetchall()
    expected = [
        ("singleton_id", "INTEGER", 1, 1),
        ("format_version", "INTEGER", 1, 0),
        ("payload", "BLOB", 1, 0),
        ("mac", "BLOB", 1, 0),
    ]
    if [(row[1], row[2], row[3], row[5]) for row in columns] != expected:
        raise AccountIntegrityError("invalid account schema")
    ddl = conn.execute(
        "SELECT sql FROM sqlite_schema WHERE type = 'table' AND name = 'account_state'"
    ).fetchone()
    declaration = re.sub(r"\s+", "", ddl[0].upper()) if ddl else ""
    if not all(
        check in declaration
        for check in (
            "CHECK(SINGLETON_ID=1)",
            "CHECK(FORMAT_VERSION=1)",
            "CHECK(LENGTH(PAYLOAD)BETWEEN1AND16384)",
            "CHECK(LENGTH(MAC)=32)",
        )
    ):
        raise AccountIntegrityError("invalid account constraints")


def read_manifest(conn: sqlite3.Connection, config: Config) -> Manifest:
    try:
        rows = conn.execute(
            "SELECT singleton_id, format_version, "
            "CASE WHEN typeof(payload) = 'blob' AND length(payload) BETWEEN 1 AND 16384 "
            "THEN payload END, CASE WHEN typeof(mac) = 'blob' AND length(mac) = 32 "
            "THEN mac END FROM account_state LIMIT 2"
        ).fetchall()
        if len(rows) != 1 or rows[0][:2] != (1, 1):
            raise AccountIntegrityError("unexpected account state row")
        return decode_manifest(rows[0][2], rows[0][3], config.installation_id, config.account_key())
    except (AccountStateError, ConfigError) as exc:
        raise AccountIntegrityError("account state unavailable") from exc
    except sqlite3.Error as exc:
        raise StorageError("account state unavailable") from exc


def write_manifest(conn: sqlite3.Connection, config: Config, state: Manifest) -> None:
    if state.installation_id != config.installation_id:
        raise StorageError("wrong manifest installation")
    payload, mac = encode_manifest(state, config.account_key())
    if (
        conn.execute(
            "UPDATE account_state SET payload = ?, mac = ? WHERE singleton_id = 1", (payload, mac)
        ).rowcount
        != 1
    ):
        raise StorageError("account state is missing")


def validate_store(config: Config, *, allow_pending_recovery: bool = False) -> None:
    """Validate required schema and identity without creating/replacing data."""
    try:
        config.validate_directory()
        with closing(open_existing(config.database, read_only=True)) as conn:
            _validate_schema(conn, config.installation_id)
            if read_manifest(conn, config).recovery_pending_roles and not allow_pending_recovery:
                raise StorageError("account reconciliation required")
    except (sqlite3.Error, ConfigError) as exc:
        raise StorageError("storage validation failed") from exc


@contextmanager
def _file_lock(directory: Path, name: str, *, shared: bool = False) -> Iterator[None]:
    fd: int | None = None
    try:
        fd = os.open(directory / f".{name}.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.geteuid()
            or info.st_mode & 0o077
            or info.st_nlink != 1
        ):
            raise StorageError(f"invalid {name} lock")
        try:
            mode = fcntl.LOCK_SH if shared else fcntl.LOCK_EX
            fcntl.flock(fd, mode | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ConflictError(f"{name} lock busy") from exc
        yield
    except OSError as exc:
        raise StorageError(f"{name} lock unavailable") from exc
    finally:
        if fd is not None:
            os.close(fd)


def maintenance_lock(directory: Path, *, shared: bool = False) -> AbstractContextManager[None]:
    """Serialize exclusive work while permitting participating account operations."""
    return _file_lock(directory, "maintenance", shared=shared)


@contextmanager
def serve_lock(directory: Path) -> Iterator[None]:
    with maintenance_lock(directory, shared=True), _file_lock(directory, "serve"):
        yield


def kdf_lock(directory: Path) -> AbstractContextManager[None]:
    return _file_lock(directory, "kdf")


def _seed_manifest(conn: sqlite3.Connection, config: Config) -> None:
    state = Manifest(1, config.installation_id, None, None)
    payload, mac = encode_manifest(state, config.account_key())
    conn.execute("INSERT INTO account_state VALUES (1, 1, ?, ?)", (payload, mac))


def _create_schema(path: Path, config: Config) -> None:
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
                    installation_id=config.installation_id,
                    initialized_at=datetime.now(UTC).isoformat(),
                )
            )
    finally:
        engine.dispose()


def _publish(stage: Path, destination: Path) -> None:
    with stage.open("rb") as handle:
        os.fsync(handle.fileno())
    try:
        publish_exclusive(stage, destination)
    except FileExistsError as exc:
        raise ConflictError("database already exists") from exc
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
            _create_schema(stage, config)
            with closing(open_existing(stage)) as conn, conn:
                _seed_manifest(conn, config)
                _validate_schema(conn, config.installation_id)
                read_manifest(conn, config)
            _publish(stage, config.database)
        except (OSError, SQLAlchemyError, sqlite3.Error, ConfigError) as exc:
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


def _require_no_sidecars(path: Path) -> None:
    if any(os.path.lexists(f"{path}{suffix}") for suffix in ("-journal", "-wal", "-shm")):
        raise StorageError("storage sidecars require operator review")


def migrate(config: Config) -> Path:
    """Verify the only supported R001 revision and stage changes away from the live store."""
    config.validate_directory()
    with maintenance_lock(config.data_dir):
        _require_no_sidecars(config.database)
        recovery: Path | None = None
        stage: Path | None = None
        recovery_verified = False
        try:
            with closing(open_existing(config.database)) as source:
                source.execute("BEGIN IMMEDIATE")
                revision_rows = source.execute("SELECT version_num FROM alembic_version").fetchall()
                if revision_rows == [(FOUNDATION_REVISION,)]:
                    starting_revision = FOUNDATION_REVISION
                elif revision_rows == [(REVISION,)]:
                    starting_revision = REVISION
                else:
                    raise StorageError("incompatible database revision")
                _validate_schema(source, config.installation_id, revision=starting_revision)
                if starting_revision == REVISION:
                    read_manifest(source, config)
                else:
                    config.account_key()
                fd, name = tempfile.mkstemp(prefix=".pre-migrate-", dir=config.data_dir)
                os.close(fd)
                recovery = Path(name)
                shutil.copyfile(config.database, recovery)
                source.rollback()
            with closing(open_existing(recovery, read_only=True)) as copy:
                _validate_schema(copy, config.installation_id, revision=starting_revision)
                if starting_revision == REVISION:
                    read_manifest(copy, config)
            with recovery.open("rb") as handle:
                os.fsync(handle.fileno())
            _sync_directory(config.data_dir)
            recovery_verified = True

            fd, name = tempfile.mkstemp(prefix=".migration-", dir=config.data_dir)
            os.close(fd)
            stage = Path(name)
            shutil.copyfile(recovery, stage)
            _upgrade(stage)
            if starting_revision == FOUNDATION_REVISION:
                with closing(open_existing(stage)) as candidate, candidate:
                    _seed_manifest(candidate, config)
                    _validate_schema(candidate, config.installation_id)
                    read_manifest(candidate, config)
                with stage.open("rb") as handle:
                    os.fsync(handle.fileno())
                os.replace(stage, config.database)
                _sync_directory(config.data_dir)
            else:
                with closing(open_existing(stage, read_only=True)) as candidate:
                    _validate_schema(candidate, config.installation_id)
                    read_manifest(candidate, config)
                with stage.open("rb") as changed, recovery.open("rb") as original:
                    if (
                        hashlib.file_digest(changed, "sha256").digest()
                        != hashlib.file_digest(original, "sha256").digest()
                    ):
                        raise StorageError("unexpected changes to current revision")
            return recovery
        except (OSError, SQLAlchemyError, sqlite3.Error, ConfigError) as exc:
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
        _require_no_sidecars(config.database)
        stage: Path | None = None
        damaged: Path | None = None
        preserved = False
        try:
            with closing(open_existing(recovery, read_only=True)) as source:
                _validate_schema(source, config.installation_id)
                read_manifest(source, config)
            fd, filename = tempfile.mkstemp(prefix=".restore-", dir=config.data_dir)
            os.close(fd)
            stage = Path(filename)
            shutil.copyfile(recovery, stage)
            with closing(open_existing(stage)) as candidate, candidate:
                _validate_schema(candidate, config.installation_id)
                state = read_manifest(candidate, config)
                roles = tuple(
                    sorted(account.role for account in (state.student, state.instructor) if account)
                )
                write_manifest(candidate, config, replace(state, recovery_pending_roles=roles))
                read_manifest(candidate, config)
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
            with closing(open_existing(config.database, read_only=True)) as published:
                _validate_schema(published, config.installation_id)
                read_manifest(published, config)
            return damaged
        except (OSError, sqlite3.Error) as exc:
            raise StorageError("recovery failed") from exc
        finally:
            if stage is not None:
                stage.unlink(missing_ok=True)
            if damaged is not None and not preserved:
                damaged.unlink(missing_ok=True)
