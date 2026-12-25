"""HTTP authorization is derived from the verified session."""

from fastapi.testclient import TestClient


def test_passive_view_and_lifecycle_denied_unauthenticated(client: TestClient) -> None:
    headers = {"Origin": "https://tracker.home.arpa", "X-R002-Request": "1"}
    assert (
        client.get("/api/v1/session", headers={"Origin": "https://other.home.arpa"}).status_code
        == 400
    )
    for operation in ("logout", "activity"):
        path = f"/api/v1/session/{operation}"
        assert client.post(path, headers=headers).status_code == 401
        assert (
            client.post(path, headers={**headers, "Origin": "https://other.home.arpa"}).status_code
            == 400
        )
    assert client.post("/api/v1/account/create", headers=headers).status_code == 405
