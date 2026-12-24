import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from martial_arts_tracker.config import Config
from martial_arts_tracker.db import REVISION, initialize, validate_store

IDENTITY = "cdbd829b-2578-4fe4-8d30-1b3d26cb984b"


@pytest.fixture
def config(tmp_path: Path, account_key_path: Path) -> Config:
    return Config.from_mapping(
        {
            "R001_DATA_DIR": str(tmp_path),
            "R002_ACCOUNT_KEY_FILE": str(account_key_path),
            "R001_INSTALLATION_ID": IDENTITY,
            "R001_PROXY_PEER": "172.31.80.2",
            "R001_BUILD_VERSION": "0.1.0-test",
        }
    )


def test_initial_revision_and_constraints(config: Config) -> None:
    initialize(config)
    validate_store(config)
    with closing(sqlite3.connect(config.database)) as conn, conn:
        assert conn.execute("SELECT version_num FROM alembic_version").fetchone() == (REVISION,)
        assert conn.execute(
            "SELECT singleton_id, installation_id FROM installation"
        ).fetchone() == (1, IDENTITY)
        assert conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall() == [("account_state",), ("alembic_version",), ("installation",)]
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO installation VALUES (?, ?, ?)", (2, IDENTITY, "x"))


def test_alembic_comparison_is_existing_only(app_config, monkeypatch) -> None:
    from alembic import command
    from alembic.config import Config as AlembicConfig

    monkeypatch.setenv("R001_DATA_DIR", str(app_config.data_dir))
    monkeypatch.setenv("R002_ACCOUNT_KEY_FILE", str(app_config.key_file))
    monkeypatch.setenv("R001_INSTALLATION_ID", app_config.installation_id)
    monkeypatch.setenv("R001_PROXY_PEER", app_config.proxy_peer)
    monkeypatch.setenv("R001_BUILD_VERSION", app_config.version)
    config = AlembicConfig("alembic.ini")
    before = app_config.database.read_bytes()
    command.check(config)
    assert app_config.database.read_bytes() == before
    with pytest.raises(RuntimeError, match="offline migrations"):
        command.upgrade(config, "head", sql=True)
    app_config.database.unlink()
    with pytest.raises(RuntimeError):
        command.check(config)
    assert not app_config.database.exists()


def test_wrong_journal_mode_and_non_utc_timestamp_fail_validation(app_config) -> None:
    from martial_arts_tracker.db import StorageError

    with closing(sqlite3.connect(app_config.database)) as conn, conn:
        conn.execute("UPDATE installation SET initialized_at = ?", ("2026-12-21T12:00:00+01:00",))
    with pytest.raises(StorageError, match="timestamp"):
        validate_store(app_config)
    with closing(sqlite3.connect(app_config.database)) as conn:
        assert conn.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
    with pytest.raises(StorageError, match="journal mode"):
        validate_store(app_config)
