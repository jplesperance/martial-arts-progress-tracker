"""Two persistent role slots through an ordinary account administration operation."""

import pytest

from martial_arts_tracker.accounts import Role
from martial_arts_tracker.config import Config
from martial_arts_tracker.db import ConflictError
from martial_arts_tracker.operator_accounts import admin_account


def test_two_slots_and_duplicate_deny(app_config: Config) -> None:
    student = admin_account(
        app_config,
        "create",
        Role.STUDENT,
        username="student-test",
        prompt=lambda: "A synthetic student password",
    )
    assert student.username == "student-test"
    with pytest.raises(ConflictError):
        admin_account(
            app_config,
            "create",
            Role.INSTRUCTOR,
            username="Student-Test",
            prompt=lambda: "A synthetic instructor password",
        )
    other = admin_account(
        app_config,
        "create",
        Role.INSTRUCTOR,
        username="instructor-test",
        prompt=lambda: "A synthetic instructor password",
    )
    assert other.account_id != student.account_id
    with pytest.raises(ConflictError):
        admin_account(
            app_config,
            "create",
            Role.STUDENT,
            username="third-user",
            prompt=lambda: "A synthetic extra password",
        )


def test_account_status_and_reconciliation_authorization(app_config: Config) -> None:
    from contextlib import closing
    from dataclasses import replace

    from martial_arts_tracker.db import open_existing, read_manifest, write_manifest

    created = admin_account(
        app_config,
        "create",
        Role.STUDENT,
        username="student-test",
        prompt=lambda: "A synthetic student password",
    )
    updated = admin_account(
        app_config, "reset-password", Role.STUDENT, prompt=lambda: "A different synthetic password"
    )
    assert updated.account_id == created.account_id
    assert updated.auth_revision == created.auth_revision + 1
    assert not admin_account(app_config, "disable", Role.STUDENT).active
    with pytest.raises(ConflictError):
        admin_account(app_config, "disable", Role.STUDENT)
    assert admin_account(app_config, "enable", Role.STUDENT).active
    with pytest.raises(ConflictError):
        admin_account(
            app_config,
            "reconcile",
            Role.STUDENT,
            activate=False,
            prompt=lambda: "A reconciliation synthetic password",
        )

    with closing(open_existing(app_config.database)) as conn, conn:
        state = read_manifest(conn, app_config)
        write_manifest(conn, app_config, replace(state, recovery_pending_roles=(Role.STUDENT,)))
    with pytest.raises(ConflictError):
        admin_account(app_config, "disable", Role.STUDENT)
    reconciled = admin_account(
        app_config,
        "reconcile",
        Role.STUDENT,
        activate=False,
        prompt=lambda: "A reconciliation synthetic password",
    )
    assert not reconciled.active
    assert reconciled.account_id == created.account_id


def test_stale_operator_snapshot_cannot_overwrite_current_revision(app_config: Config) -> None:
    original = admin_account(
        app_config,
        "create",
        Role.STUDENT,
        username="student-test",
        prompt=lambda: "An original synthetic password",
    )

    def during_prompt() -> str:
        admin_account(app_config, "disable", Role.STUDENT)
        return "A synthetic stale replacement password"

    with pytest.raises(ConflictError, match="state changed"):
        admin_account(app_config, "reset-password", Role.STUDENT, prompt=during_prompt)
    result = admin_account(app_config, "enable", Role.STUDENT)
    assert result.auth_revision == original.auth_revision + 2
    assert result.credential == original.credential


def test_invalid_operator_operation_and_missing_inputs(app_config: Config) -> None:
    with pytest.raises(ValueError, match="unknown"):
        admin_account(app_config, "remove", Role.STUDENT)
    with pytest.raises(ValueError, match="username"):
        admin_account(app_config, "create", Role.STUDENT)
    with pytest.raises(ValueError, match="status"):
        admin_account(app_config, "reconcile", Role.STUDENT)
    with pytest.raises(ValueError, match="input"):
        admin_account(app_config, "create", Role.STUDENT, username="student-test")
