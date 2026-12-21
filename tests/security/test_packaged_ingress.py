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

        # Body-limit rejection retains the required headers whenever HTTP is emitted.
        try:
            denied = client.request("GET", url, content=b"a" * 16385)
        except (httpx.ReadError, httpx.RemoteProtocolError):
            pass
        else:
            assert denied.status_code == 413
            assert_protected(denied)

        recovered = client.get(url)
        assert recovered.status_code == 200
        assert_protected(recovered)


def test_caddy_parser_431_closes_without_reflection(candidate_url: str) -> None:
    """Verify the specific pre-routing exception approved in ADR-008."""
    host = candidate_url.removeprefix("https://")
    context = ssl.create_default_context(cafile=os.environ["R001_TEST_CA"])
    for family in (socket.AF_INET, socket.AF_INET6):
        addresses = socket.getaddrinfo(host, 443, family, socket.SOCK_STREAM)
        assert addresses, f"no DNS address for {family.name}"
        with socket.socket(family, socket.SOCK_STREAM) as connection:
            connection.settimeout(5)
            connection.connect(addresses[0][4])
            with context.wrap_socket(connection, server_hostname=host) as tls:
                # Do not ask the server to close: closure must follow parser rejection.
                tls.sendall(
                    f"GET /api/v1/status HTTP/1.1\r\nHost: {host}\r\n".encode()
                    + b"X-Oversized: synthetic-non-reflectable-marker-"
                    + b"a" * (32 * 1024)
                    + b"\r\n\r\n"
                )
                with http.client.HTTPResponse(tls) as response:
                    response.begin()
                    assert response.status == 431
                    assert response.getheader("Content-Type") == "text/plain; charset=utf-8"
                    assert response.getheader("Connection", "").lower() == "close"
                    # This fixed Go parser response distinguishes it from a routed 431.
                    assert response.read(121) == b"431 Request Header Fields Too Large"
                    assert response.read(1) == b""
                assert tls.recv(1) == b""
    with httpx.Client(verify=context, timeout=5, follow_redirects=False) as client:
        recovered = client.get(candidate_url + "/api/v1/status")
        assert recovered.status_code == 200
        assert recovered.json()["version"] == os.environ["R001_EXPECTED_BUILD_VERSION"]
        assert_protected(recovered)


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
