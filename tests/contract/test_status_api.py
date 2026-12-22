from fastapi.testclient import TestClient

from martial_arts_tracker.config import Config


def test_status_minimal_and_headers(client: TestClient) -> None:
    result = client.get("/api/v1/status")
    assert result.status_code == 200
    assert result.json() == {
        "application": "Black Tiger Martial Arts Tracker",
        "version": "test-version",
        "status": "ready",
    }
    assert result.headers["cache-control"] == "no-store"
    assert "object-src 'none'" in result.headers["content-security-policy"]
    assert "base-uri 'none'" in result.headers["content-security-policy"]


def test_status_unavailable(client: TestClient, app_config: Config) -> None:
    app_config.database.unlink()
    result = client.get("/api/v1/status")
    assert result.status_code == 503
    assert result.json()["code"] == "unavailable"
    assert not app_config.database.exists()


def test_status_methods_and_input(client: TestClient) -> None:
    response = client.post("/api/v1/status")
    assert response.status_code == 405
    assert response.headers["allow"] == "GET"
    assert response.json()["code"] == "method_not_allowed"
    assert client.get("/api/v1/status?x=1").status_code == 400
    assert client.request("GET", "/api/v1/status", content=b"x").status_code == 400
    assert client.request("GET", "/api/v1/status", content=b"x" * 16385).status_code == 413
