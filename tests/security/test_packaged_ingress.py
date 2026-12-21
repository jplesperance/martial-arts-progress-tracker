import http.client
import json
import os
import socket
import ssl

import httpx
import pytest

pytestmark = pytest.mark.e2e


def assert_protected(response: httpx.Response) -> None:
    assert response.headers["Strict-Transport-Security"] == "max-age=31536000; includeSubDomains"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    for directive in ("object-src 'none'", "base-uri 'none'", "frame-ancestors 'none'"):
        assert directive in response.headers["Content-Security-Policy"]
    if response.status_code >= 400 or response.url.path == "/api/v1/status":
        assert response.headers["Cache-Control"] == "no-store"


def test_packaged_https(candidate_url: str) -> None:
    ca = os.environ.get("R001_TEST_CA")
    assert ca, "verified test CA required"
    context = ssl.create_default_context(cafile=ca)
    with httpx.Client(verify=context, timeout=5, follow_redirects=False) as client:
        url = candidate_url + "/api/v1/status"
        response = client.get(url)
        assert response.status_code == 200
        assert response.json() == {
            "application": "Black Tiger Martial Arts Tracker",
            "version": os.environ["R001_EXPECTED_BUILD_VERSION"],
            "status": "ready",
        }
        assert_protected(response)
        for method, target, kwargs, expected in (
            ("POST", url, {}, 405),
            ("GET", url + "?unexpected=1", {}, 400),
            ("GET", url, {"headers": {"Origin": "https://invalid.example"}}, 400),
            ("GET", url, {"headers": {"X-Forwarded-For": "127.0.0.1"}}, 400),
            ("GET", candidate_url + "/docs", {}, 404),
            ("GET", candidate_url + "/assets/absent.js", {}, 404),
        ):
            denied = client.request(method, target, **kwargs)
            assert denied.status_code == expected
            assert_protected(denied)

        # Pre-routing framing failures may close the connection without an HTTP response.
        for kwargs, expected in (
            ({"content": b"a" * 16385}, 413),
            ({"headers": {"X-Oversized": "a" * (32 * 1024)}}, 431),
        ):
            try:
                denied = client.request("GET", url, **kwargs)
            except (httpx.ReadError, httpx.RemoteProtocolError):
                continue
            assert denied.status_code == expected
            assert_protected(denied)


def test_status_over_both_address_families(candidate_url: str) -> None:
    host = candidate_url.removeprefix("https://")
    context = ssl.create_default_context(cafile=os.environ["R001_TEST_CA"])
    for family in (socket.AF_INET, socket.AF_INET6):
        addresses = socket.getaddrinfo(host, 443, family, socket.SOCK_STREAM)
        assert addresses, f"no DNS address for {family.name}"
        with socket.socket(family, socket.SOCK_STREAM) as connection:
            connection.settimeout(5)
            connection.connect(addresses[0][4])
            with context.wrap_socket(connection, server_hostname=host) as tls:
                tls.sendall(
                    f"GET /api/v1/status HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n".encode()
                )
                with http.client.HTTPResponse(tls) as response:
                    response.begin()
                    assert response.status == 200
                    assert response.getheader("Cache-Control") == "no-store"
                    assert json.loads(response.read()) == {
                        "application": "Black Tiger Martial Arts Tracker",
                        "version": os.environ["R001_EXPECTED_BUILD_VERSION"],
                        "status": "ready",
                    }
