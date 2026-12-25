"""A known recovered manifest is published only with its startup gate in place."""

from pathlib import Path

import pytest

from martial_arts_tracker import db
from martial_arts_tracker.accounts import Role
from martial_arts_tracker.config import Config
from martial_arts_tracker.operator_accounts import admin_account


def test_recovery_reconciliation_survives_publication_interruption(
    app_config: Config, monkeypatch
) -> None:
    created = admin_account(
        app_config,
        "create",
        Role.STUDENT,
        username="student-test",
        prompt=lambda: "One original synthetic password",
    )
    recovery = db.migrate(app_config)
    reset = admin_account(
        app_config, "reset-password", Role.STUDENT, prompt=lambda: "An updated synthetic password"
    )
    assert reset.credential != created.credential
    former = app_config.database.read_bytes()
    original = db.os.replace

    def refuse_publication(source: Path, destination: Path) -> None:
        raise OSError("controlled interruption")

    with monkeypatch.context() as temporary:
        temporary.setattr(db.os, "replace", refuse_publication)
        with pytest.raises(db.StorageError):
            db.restore_recovery(app_config, recovery.name)
    assert app_config.database.read_bytes() == former
    db.validate_store(app_config)

    def interrupt_after_publication(source: Path, destination: Path) -> None:
        original(source, destination)
        raise OSError("controlled interruption after publication")

    with monkeypatch.context() as temporary:
        temporary.setattr(db.os, "replace", interrupt_after_publication)
        with pytest.raises(db.StorageError):
            db.restore_recovery(app_config, recovery.name)
    with pytest.raises(db.StorageError, match="reconciliation"):
        db.validate_store(app_config)
    reconciled = admin_account(
        app_config,
        "reconcile",
        Role.STUDENT,
        activate=True,
        prompt=lambda: "A recovered synthetic password",
    )
    assert reconciled.account_id == created.account_id
    assert reconciled.credential not in (created.credential, reset.credential)
    db.validate_store(app_config)
