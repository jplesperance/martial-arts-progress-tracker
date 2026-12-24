"""In-process transport denials for the R002 login/session routes."""

from fastapi.testclient import TestClient

ORIGIN = {"Origin": "https://tracker.home.arpa", "X-R002-Request": "1"}


def test_auth_rejects_duplicate_credentials_and_oversized_login(client: TestClient) -> None:
    duplicated = client.get(
        "/api/v1/session", headers={"Cookie": "__Host-r002-session=x; __Host-r002-session=y"}
    )
    assert duplicated.status_code == 400
    assert duplicated.headers["cache-control"] == "no-store"
    oversize = client.post(
        "/api/v1/session/login",
        content=b"x" * 16_385,
        headers={**ORIGIN, "Content-Type": "application/json"},
    )
    assert oversize.status_code == 413
    assert oversize.json()["code"] == "request_too_large"


def test_auth_rejects_content_encoding_and_unexpected_method(client: TestClient) -> None:
    path = "/api/v1/session/login"
    encoded = client.post(path, json={}, headers={**ORIGIN, "Content-Encoding": "gzip"})
    assert encoded.status_code == 400
    unexpected = client.get(path)
    assert unexpected.status_code == 405
    assert unexpected.headers["allow"] == "POST"
