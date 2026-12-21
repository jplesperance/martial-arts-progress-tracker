from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from martial_arts_tracker.config import Config


@pytest.mark.parametrize(
    "headers",
    [
        {"host": "outside.example"},
        {"origin": "https://outside.example"},
        {"x-forwarded-for": "127.0.0.1"},
        {"forwarded": "for=127.0.0.1"},
        {"content-length": "0", "transfer-encoding": "chunked"},
    ],
)
def test_bad_authority_forwarding_and_framing(client: TestClient, headers: dict[str, str]) -> None:
    result = client.get("/api/v1/status", headers=headers)
    assert result.status_code == 400
    assert result.headers["cache-control"] == "no-store"
    assert result.json()["code"] == "bad_request"


def test_only_proxy_or_probe(app_config: Config, static_assets: Path) -> None:
    from martial_arts_tracker.app import create_app

    app = create_app(app_config, static_assets)
    other = TestClient(app, base_url="https://tracker.home.arpa", client=("172.31.80.3", 123))
    assert other.get("/api/v1/status").status_code == 400
    probe = TestClient(app, base_url="https://tracker.home.arpa", client=("127.0.0.1", 123))
    assert probe.get("/api/v1/status").status_code == 200
    assert probe.get("/").status_code == 400


def test_oversized_headers(client: TestClient) -> None:
    result = client.get("/api/v1/status", headers={"x-large": "x" * 16385})
    assert result.status_code == 431
    assert result.headers["cache-control"] == "no-store"
    assert result.headers["strict-transport-security"] == "max-age=31536000; includeSubDomains"
    assert result.headers["x-content-type-options"] == "nosniff"
    assert result.headers["referrer-policy"] == "no-referrer"
    for directive in ("object-src 'none'", "base-uri 'none'", "frame-ancestors 'none'"):
        assert directive in result.headers["content-security-policy"]
    assert result.text == "Headers too large"
