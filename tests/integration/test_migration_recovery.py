from contextlib import closing
from dataclasses import replace

import pytest
from persistence_fixture import add_marker, read_marker

from martial_arts_tracker import db


def test_migrate_preserves_identity_and_marker(app_config) -> None:
    add_marker(app_config, "marker", "synthetic")
    before = app_config.database.read_bytes()
    recovery = db.migrate(app_config)
    assert recovery.parent == app_config.data_dir
    assert recovery.stat().st_mode & 0o777 == 0o600
    assert recovery.read_bytes() == before
    assert read_marker(app_config, "marker") == ("marker", "synthetic")
    db.validate_store(app_config)


def test_failed_staged_migration_preserves_original(app_config, monkeypatch) -> None:
    add_marker(app_config, "marker", "synthetic")
    before = app_config.database.read_bytes()

    def fail(path):
        path.write_bytes(b"controlled invalid result")
        raise db.StorageError("controlled test failure")

    monkeypatch.setattr(db, "_upgrade", fail)
    with pytest.raises(db.StorageError):
        db.migrate(app_config)
    assert app_config.database.read_bytes() == before
    copies = list(app_config.data_dir.glob(".pre-migrate-*"))
    assert len(copies) == 1 and copies[0].read_bytes() == before
    assert read_marker(app_config, "marker") == ("marker", "synthetic")


def test_wrong_revision_identity_and_lock_fail_before_copy(app_config) -> None:
    with db.maintenance_lock(app_config.data_dir), pytest.raises(db.ConflictError):
        db.migrate(app_config)
    with pytest.raises(db.StorageError):
        db.migrate(replace(app_config, installation_id="00000000-0000-4000-8000-000000000000"))
    with closing(db.open_existing(app_config.database)) as connection, connection:
        connection.execute("UPDATE alembic_version SET version_num = 'unsupported'")
    before = app_config.database.read_bytes()
    with pytest.raises(db.StorageError):
        db.migrate(app_config)
    assert app_config.database.read_bytes() == before
    assert not list(app_config.data_dir.glob(".pre-migrate-*"))


def test_operator_recovery_validates_copy_and_preserves_damaged_store(app_config) -> None:
    add_marker(app_config, "marker", "synthetic")
    recovery = db.migrate(app_config)
    app_config.database.write_bytes(b"controlled corruption")
    with pytest.raises(db.StorageError):
        db.validate_store(app_config)
    damaged = db.restore_recovery(app_config, recovery.name)
    assert damaged.read_bytes() == b"controlled corruption"
    assert read_marker(app_config, "marker") == ("marker", "synthetic")
    with pytest.raises(db.StorageError):
        db.restore_recovery(app_config, "../unsafe")


def test_missing_store_recovery_and_sidecar_denial(app_config) -> None:
    recovery = db.migrate(app_config)
    original = app_config.database.read_bytes()
    sidecar = app_config.database.with_name(app_config.database.name + "-wal")
    sidecar.write_bytes(b"synthetic interrupted transaction")
    with pytest.raises(db.StorageError, match="sidecars"):
        db.restore_recovery(app_config, recovery.name)
    assert app_config.database.read_bytes() == original
    assert sidecar.read_bytes() == b"synthetic interrupted transaction"
    sidecar.unlink()
    app_config.database.unlink()
    assert db.restore_recovery(app_config, recovery.name) is None
    assert app_config.database.read_bytes() == original
    db.validate_store(app_config)
