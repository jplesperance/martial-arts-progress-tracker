from martial_arts_tracker.security import response_headers


def test_security_headers() -> None:
    headers = response_headers()
    assert headers["Strict-Transport-Security"] == "max-age=31536000; includeSubDomains"
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["Referrer-Policy"] == "no-referrer"
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]


def test_asgi_boundary_rejects_malformed_and_interrupted_requests(app_config) -> None:
    import asyncio

    from martial_arts_tracker.security import HttpBoundary

    async def invoke(*, client=("172.31.80.2", 123), headers=(), messages=(), timeout=False):
        async def downstream(scope, receive, send):
            raise AssertionError("rejected request reached the application")

        incoming = iter(messages)
        sent = []

        async def receive():
            if timeout:
                raise TimeoutError
            return next(incoming)

        async def send(message):
            sent.append(message)

        scope = {
            "type": "http",
            "path": "/api/v1/status",
            "method": "GET",
            "client": client,
            "headers": [(b"host", b"tracker.home.arpa"), *headers],
        }
        await HttpBoundary(downstream, app_config)(scope, receive, send)
        return sent

    for client in (None, ("invalid-address", 123)):
        messages = asyncio.run(invoke(client=client))
        assert messages[0]["status"] == 400
    messages = asyncio.run(invoke(headers=[(b"content-length", b"invalid")]))
    assert messages[0]["status"] == 400
    messages = asyncio.run(invoke(messages=[{"type": "http.disconnect"}]))
    assert messages == []
    messages = asyncio.run(invoke(messages=[{"type": "http.request", "body": b"x" * 16385}]))
    assert messages[0]["status"] == 413
    messages = asyncio.run(invoke(timeout=True))
    assert messages[0]["status"] == 400


def test_asgi_boundary_normalizes_unexpected_failure_and_forwards_empty_body(app_config) -> None:
    import asyncio

    from martial_arts_tracker.security import HttpBoundary

    async def downstream(scope, receive, send):
        assert await receive() == {"type": "http.request", "body": b"", "more_body": False}
        raise RuntimeError("synthetic private error")

    async def receive():
        return {"type": "http.request", "body": b""}

    sent = []

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http",
        "path": "/api/v1/status",
        "method": "GET",
        "client": ("172.31.80.2", 123),
        "headers": [(b"host", b"tracker.home.arpa")],
    }
    asyncio.run(HttpBoundary(downstream, app_config)(scope, receive, send))
    assert sent[0]["status"] == 500
    assert dict(sent[0]["headers"])[b"cache-control"] == b"no-store"
    assert b"synthetic private error" not in sent[1]["body"]
