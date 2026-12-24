"""R002 login and session transports on the ordinary app entry point."""

from fastapi.testclient import TestClient

ORIGIN = {
    "Origin": "https://tracker.home.arpa",
    "X-R002-Request": "1",
}


def test_session_view_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/session")
    assert response.status_code == 401
    assert response.json()["code"] == "unauthenticated"
    assert response.headers["cache-control"] == "no-store"


def test_unknown_username_has_generic_denial(client: TestClient) -> None:
    response = client.post(
        "/api/v1/session/login",
        json={"username": "unknown", "password": "synthetic password"},
        headers=ORIGIN,
    )
    assert response.status_code == 401
    assert response.json()["code"] == "invalid_credentials"
    assert "set-cookie" not in response.headers


def test_login_requires_exact_origin_marker_and_json_shape(client: TestClient) -> None:
    route = "/api/v1/session/login"
    assert (
        client.post(route, json={"username": "unknown", "password": "synthetic"}).status_code == 400
    )
    invalid = client.post(
        route,
        content=b'{"username":"first","username":"second","password":"synthetic"}',
        headers={**ORIGIN, "Content-Type": "application/json"},
    )
    assert invalid.status_code == 400
    assert invalid.json()["code"] == "bad_request"
