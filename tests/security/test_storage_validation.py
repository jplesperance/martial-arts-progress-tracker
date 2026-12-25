import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from martial_arts_tracker.config import Config
from martial_arts_tracker.db import StorageError, initialize, validate_store


def config_for(path: Path, identity: str = "cdbd829b-2578-4fe4-8d30-1b3d26cb984b") -> Config:
    key = path / "synthetic-key"
    if not key.exists():
        key.write_bytes(b"k" * 32)
        key.chmod(0o400)
    return Config.from_mapping(
        {
            "R001_DATA_DIR": str(path),
            "R002_ACCOUNT_KEY_FILE": str(key),
            "R001_INSTALLATION_ID": identity,
            "R001_PROXY_PEER": "172.31.80.2",
            "R001_BUILD_VERSION": "0.1.0-test",
        }
    )


def test_missing_store_is_not_created(tmp_path: Path) -> None:
    cfg = config_for(tmp_path)
    with pytest.raises(StorageError):
        validate_store(cfg)
    assert not cfg.database.exists()


def test_wrong_identity_and_revision(tmp_path: Path) -> None:
    cfg = config_for(tmp_path)
    initialize(cfg)
    with pytest.raises(StorageError):
        validate_store(config_for(tmp_path, "476e0cde-aa10-476b-9120-c8e128f8583b"))
    with closing(sqlite3.connect(cfg.database)) as conn, conn:
        conn.execute("UPDATE alembic_version SET version_num = ?", ("unknown",))
    with pytest.raises(StorageError):
        validate_store(cfg)


def test_symlink_store_rejected(tmp_path: Path) -> None:
    cfg = config_for(tmp_path)
    other = tmp_path / "other"
    other.write_text("not a database")
    cfg.database.symlink_to(other)
    with pytest.raises(StorageError):
        validate_store(cfg)
    assert other.read_text() == "not a database"


def test_invalid_store_and_permissions(tmp_path: Path) -> None:
    cfg = config_for(tmp_path)
    cfg.database.write_bytes(b"not sqlite")
    cfg.database.chmod(0o600)
    with pytest.raises(StorageError):
        validate_store(cfg)
    cfg.database.chmod(0o666)
    with pytest.raises(StorageError):
        validate_store(cfg)


def test_locked_store_fails_without_replacement(tmp_path: Path) -> None:
    cfg = config_for(tmp_path)
    initialize(cfg)
    with closing(sqlite3.connect(cfg.database)) as conn, conn:
        conn.execute("BEGIN EXCLUSIVE")
        with pytest.raises(StorageError):
            validate_store(cfg)
        conn.rollback()
    validate_store(cfg)


def test_normal_validation_opens_database_read_only(tmp_path: Path, monkeypatch) -> None:
    from martial_arts_tracker import db

    cfg = config_for(tmp_path)
    initialize(cfg)
    original = db.open_existing
    observed = []

    def observe(path: Path, *, read_only: bool = False) -> sqlite3.Connection:
        observed.append(read_only)
        return original(path, read_only=read_only)

    monkeypatch.setattr(db, "open_existing", observe)
    before = cfg.database.read_bytes()
    validate_store(cfg)
    assert observed == [True]
    assert cfg.database.read_bytes() == before
