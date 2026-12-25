"""Integration checks for authenticated account schema and migration."""

import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config as AlembicConfig
from sqlalchemy import create_engine

from martial_arts_tracker.config import Config
from martial_arts_tracker.db import StorageError, initialize, migrate, validate_store
from scripts.restore_account_key import KeyRecoveryError, restore_key

IDENTITY = "cdbd829b-2578-4fe4-8d30-1b3d26cb984b"


@pytest.fixture
def r002_config(tmp_path: Path) -> Config:
    storage = tmp_path / "store"
    storage.mkdir(mode=0o700)
    key_dir = tmp_path / "key"
    key_dir.mkdir(mode=0o700)
    key = key_dir / "account-key"
    key.write_bytes(b"K" * 32)
    key.chmod(0o400)
    return Config(storage, IDENTITY, "172.31.80.2", "test-version", key)


def test_fresh_schema_requires_valid_signed_singleton(r002_config: Config) -> None:
    initialize(r002_config)
    validate_store(r002_config)
    with closing(sqlite3.connect(r002_config.database)) as conn, conn:
        assert conn.execute("select version_num from alembic_version").fetchone() == (
            "0002_local_accounts",
        )
        assert conn.execute(
            "select singleton_id, format_version from account_state"
        ).fetchall() == [(1, 1)]
        conn.execute("delete from account_state")
    with pytest.raises(StorageError):
        validate_store(r002_config)


def test_first_migration_keeps_verified_original(r002_config: Config) -> None:
    original = r002_config.database
    original.touch(mode=0o600)
    root = Path(__file__).resolve().parents[2]
    cfg = AlembicConfig(str(root / "alembic.ini"))
    cfg.set_main_option("script_location", str(root / "migrations"))
    engine = create_engine(f"sqlite:///{original}")
    try:
        with engine.begin() as conn:
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, "0001_foundation")
            conn.exec_driver_sql(
                "insert into installation values (?, ?, ?)",
                (1, IDENTITY, "2026-12-22T00:00:00+00:00"),
            )
    finally:
        engine.dispose()
    before = original.read_bytes()
    with pytest.raises(StorageError):
        validate_store(r002_config)
    recovery = migrate(r002_config)
    assert recovery.read_bytes() == before
    validate_store(r002_config)
    with closing(sqlite3.connect(original)) as conn:
        assert conn.execute(
            "select installation_id, initialized_at from installation"
        ).fetchone() == (IDENTITY, "2026-12-22T00:00:00+00:00")


def test_wrong_manifest_key_and_extra_schema_fail_closed(r002_config: Config) -> None:
    initialize(r002_config)
    wrong_key = r002_config.data_dir.parent / "wrong-key"
    wrong_key.write_bytes(b"z" * 32)
    wrong_key.chmod(0o400)
    with pytest.raises(StorageError):
        validate_store(replace(r002_config, key_file=wrong_key))
    with closing(sqlite3.connect(r002_config.database)) as conn, conn:
        conn.execute("create table unexpected (item text)")
    with pytest.raises(StorageError, match="unexpected schema"):
        validate_store(r002_config)


def test_current_store_revalidates_after_same_key_restoration(r002_config: Config) -> None:
    initialize(r002_config)
    before = r002_config.database.read_bytes()
    assert r002_config.key_file is not None
    key = r002_config.key_file
    trusted = key.with_name("trusted")
    trusted.write_bytes(key.read_bytes())
    trusted.chmod(0o400)
    wrong = key.with_name("wrong")
    wrong.write_bytes(b"Z" * 32)
    wrong.chmod(0o400)
    key.unlink()
    with pytest.raises(StorageError):
        validate_store(r002_config)

    def authenticate(candidate: Path) -> bool:
        try:
            validate_store(replace(r002_config, key_file=candidate), allow_pending_recovery=True)
        except StorageError:
            return False
        return True

    with pytest.raises(KeyRecoveryError, match="staged key does not authenticate"):
        restore_key(wrong, key, r002_config.data_dir, authenticate, owner=key.parent.stat().st_uid)
    assert not key.exists()
    assert r002_config.database.read_bytes() == before
    restore_key(trusted, key, r002_config.data_dir, authenticate, owner=key.parent.stat().st_uid)
    validate_store(r002_config)
    assert r002_config.database.read_bytes() == before


def test_migration_rejects_sidecars_before_opening_store(
    r002_config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    from martial_arts_tracker import db

    initialize(r002_config)
    sidecar = r002_config.database.with_name("tracker.sqlite3-journal")
    sidecar.write_bytes(b"synthetic unfinished journal")
    before = r002_config.database.read_bytes()

    def unexpected_open(*args: object, **kwargs: object) -> None:
        pytest.fail("read/write open attempted before sidecar recovery decision")

    monkeypatch.setattr(db, "open_existing", unexpected_open)
    with pytest.raises(StorageError, match="sidecars"):
        migrate(r002_config)
    assert r002_config.database.read_bytes() == before
    assert sidecar.read_bytes() == b"synthetic unfinished journal"
