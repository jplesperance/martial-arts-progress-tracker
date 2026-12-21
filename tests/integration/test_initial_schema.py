import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from martial_arts_tracker.config import Config
from martial_arts_tracker.db import REVISION, initialize, validate_store

IDENTITY = "cdbd829b-2578-4fe4-8d30-1b3d26cb984b"


@pytest.fixture
def config(tmp_path: Path) -> Config:
    return Config.from_mapping(
        {
            "R001_DATA_DIR": str(tmp_path),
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
        ).fetchall() == [("alembic_version",), ("installation",)]
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO installation VALUES (?, ?, ?)", (2, IDENTITY, "x"))
