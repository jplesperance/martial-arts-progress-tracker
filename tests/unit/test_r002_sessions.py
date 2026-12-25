"""Bounded in-memory session and abuse controls."""

from martial_arts_tracker.sessions import FailureWindow, Session


def test_fixed_abuse_window_reopens_at_exact_boundary() -> None:
    window = FailureWindow()
    for time in range(5):
        window.fail(float(time))
    assert window.retry_after(4.0) == 60
    assert window.retry_after(63.9) == 1
    assert window.retry_after(64.0) is None


def test_session_activity_cannot_extend_absolute_expiry() -> None:
    from martial_arts_tracker.accounts import Role

    session = Session(
        b"k" * 32, "844702de-3ddd-40f1-b219-ea5cd72ded30", Role.STUDENT, 1, 0, 86399, "proof"
    )
    assert session.valid_at(86399)
    assert not session.valid_at(86400)
    session.last_activity_mono = 0
    assert session.valid_at(7199)
    assert not session.valid_at(7200)


def test_admission_throttle_recovery_and_restart(app_config, monkeypatch) -> None:
    import pytest

    from martial_arts_tracker import sessions as module
    from martial_arts_tracker.accounts import Role
    from martial_arts_tracker.authorization import Action
    from martial_arts_tracker.operator_accounts import admin_account

    admin_account(
        app_config,
        "create",
        Role.STUDENT,
        username="student-test",
        prompt=lambda: "Actual synthetic password",
    )
    now = [0.0]
    sessions = module.Sessions(app_config, clock=lambda: now[0])
    for _ in range(5):
        with pytest.raises(module.SessionError) as failure:
            sessions.login("unknown", "wrong", None)
        assert failure.value.status == 401
    with pytest.raises(module.SessionError) as failure:
        sessions.login("student-test", "Actual synthetic password", None)
    assert failure.value.status == 429 and failure.value.retry_after == 60
    now[0] = 60
    token, view = sessions.login("student-test", "Actual synthetic password", None)
    with pytest.raises(module.SessionError) as failure:
        sessions.login("student-test", "Actual synthetic password", token)
    assert failure.value.status == 409
    monkeypatch.setattr(module, "CAPACITY", 1)
    with pytest.raises(module.SessionError) as failure:
        sessions.login("student-test", "Actual synthetic password", None)
    assert failure.value.status == 429
    restarted = module.Sessions(app_config)
    with pytest.raises(module.SessionError) as failure:
        restarted.use(token, None, Action.SESSION_VIEW)
    assert failure.value.status == 401
    assert sessions.use(token, None, Action.SESSION_VIEW).csrf_token == view.csrf_token
    now[0] += 7200
    with pytest.raises(module.SessionError):
        sessions.use(token, None, Action.SESSION_VIEW)
