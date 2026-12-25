"""Identity, cookie and session lifecycle with actual application routes."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from martial_arts_tracker.accounts import Role
from martial_arts_tracker.config import Config
from martial_arts_tracker.operator_accounts import admin_account

ORIGIN = {"Origin": "https://tracker.home.arpa", "X-R002-Request": "1"}
STUDENT = "Only a synthetic student password"
INSTRUCTOR = "Only a synthetic instructor password"
UPDATED = "A different synthetic student password"
BASE = "/api/v1/session"


@pytest.fixture
def identities(app_config: Config) -> Iterator[None]:
    admin_account(
        app_config, "create", Role.STUDENT, username="student-test", prompt=lambda: STUDENT
    )
    admin_account(
        app_config, "create", Role.INSTRUCTOR, username="instructor-test", prompt=lambda: INSTRUCTOR
    )
    yield


def login(client: TestClient, username: str, password: str):
    return client.post(
        BASE + "/login", headers=ORIGIN, json={"username": username, "password": password}
    )


def test_password_change_revokes_one_account_and_preserves_other(
    client: TestClient,
    identities: None,
) -> None:
    with TestClient(
        client.app, base_url=str(client.base_url), client=("172.31.80.2", 12345)
    ) as other:
        student = login(client, "student-test", STUDENT)
        instructor = login(other, "instructor-test", INSTRUCTOR)
        assert instructor.status_code == student.status_code == 200
        cookie = student.headers["set-cookie"]
        assert all(
            attribute in cookie for attribute in ("Secure", "HttpOnly", "SameSite=strict", "Path=/")
        )
        csrf = student.json()["csrf_token"]
        stale_cookie = client.cookies.get("__Host-r002-session")
        assert other.get(BASE).json()["role"] == "instructor"
        change = {"current_password": STUDENT, "new_password": UPDATED}
        assert client.post(BASE + "/password", headers=ORIGIN, json=change).status_code == 403
        modified = client.post(
            BASE + "/password", headers={**ORIGIN, "X-CSRF-Token": csrf}, json=change
        )
        assert modified.status_code == 204 and "Max-Age=0" in modified.headers["set-cookie"]
        assert (
            client.get(BASE, headers={"Cookie": f"__Host-r002-session={stale_cookie}"}).status_code
            == 401
        )
        assert other.get(BASE).status_code == 200
        assert login(client, "student-test", STUDENT).status_code == 401
        new_login = login(client, "student-test", UPDATED)
        assert new_login.status_code == 200
        assert new_login.json()["account_id"] == student.json()["account_id"]


def test_account_disable_and_logout_do_not_extend_or_grant_access(
    client: TestClient,
    app_config: Config,
    identities: None,
) -> None:
    result = login(client, "student-test", STUDENT)
    assert result.status_code == 200
    headers = {**ORIGIN, "X-CSRF-Token": result.json()["csrf_token"]}
    assert client.get(BASE + "/logout").status_code == 405
    assert client.post(BASE + "/activity", headers=headers).status_code == 204
    assert client.post(BASE + "/logout", headers=headers).status_code == 204
    assert client.get(BASE).status_code == 401
    result = login(client, "student-test", STUDENT)
    assert result.status_code == 200
    admin_account(app_config, "disable", Role.STUDENT)
    assert client.get(BASE).status_code == 401
    assert login(client, "student-test", STUDENT).status_code == 401
    admin_account(app_config, "enable", Role.STUDENT)
    assert client.get(BASE).status_code == 401
    assert login(client, "student-test", STUDENT).status_code == 200
