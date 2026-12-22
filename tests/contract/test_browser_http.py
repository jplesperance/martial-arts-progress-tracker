from fastapi.testclient import TestClient


def test_shell_and_head(client: TestClient) -> None:
    get = client.get("/")
    head = client.head("/")
    assert get.status_code == head.status_code == 200
    assert "Black Tiger" in get.text
    assert head.content == b""
    assert head.headers["content-length"] == get.headers["content-length"]
    assert get.headers["cache-control"] == "no-store"


def test_manifest_assets(client: TestClient) -> None:
    response = client.get("/assets/index-12345678.js")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "max-age=86400"
    assert "javascript" in response.headers["content-type"]
    assert client.head("/assets/index-12345678.js").content == b""
    for path in ["/assets/unknown.js", "/docs", "/openapi.json", "/api/admin", "/test"]:
        assert client.get(path).status_code == 404
    response = client.get("/assets/%2e%2e/index.html")
    assert response.status_code in (400, 404)
    assert response.headers["cache-control"] == "no-store"


def test_all_emitted_responses_are_protected(client: TestClient) -> None:
    for method, path in (
        ("GET", "/"),
        ("HEAD", "/"),
        ("GET", "/assets/index-12345678.js"),
        ("GET", "/missing"),
        ("POST", "/"),
        ("GET", "/api/v1/status"),
    ):
        response = client.request(method, path)
        assert (
            response.headers["strict-transport-security"] == "max-age=31536000; includeSubDomains"
        )
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["referrer-policy"] == "no-referrer"
        for directive in ("object-src 'none'", "base-uri 'none'", "frame-ancestors 'none'"):
            assert directive in response.headers["content-security-policy"]
        if response.status_code >= 400:
            assert response.headers["cache-control"] == "no-store"


def test_missing_shell_and_symlinked_manifest_asset_are_safe_failures(
    client: TestClient, static_assets
) -> None:
    shell = static_assets / "index.html"
    shell.unlink()
    get = client.get("/")
    head = client.head("/")
    assert get.status_code == head.status_code == 503
    assert get.headers["cache-control"] == head.headers["cache-control"] == "no-store"
    assert head.headers["content-length"] == get.headers["content-length"]
    assert head.headers["content-type"] == get.headers["content-type"]
    assert head.content == b""
    asset = static_assets / "assets/index-12345678.js"
    asset.unlink()
    secret = static_assets.parent / "synthetic-private.txt"
    secret.write_text("synthetic private value")
    asset.symlink_to(secret)
    result = client.get("/assets/index-12345678.js")
    assert result.status_code == 404
    assert result.headers["cache-control"] == "no-store"
    assert "synthetic private value" not in result.text
