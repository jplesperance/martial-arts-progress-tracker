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


def test_caddy_parser_errors_close_without_reflection(candidate_url: str) -> None:
    """Exercise only the parser responses expressly approved in ADR-008/009."""
    host = candidate_url.removeprefix("https://")
    authority = f"Host: {host}\r\n".encode()
    context = ssl.create_default_context(cafile=os.environ["R001_TEST_CA"])
    cases = (
        (b"", 400, b"400 Bad Request: missing required Host header"),
        (authority + b"Host: invalid.example\r\n", 400, b"400 Bad Request"),
        (authority + b"Content-Length: 0\r\nContent-Length: 1\r\n", 400, b"400 Bad Request"),
        (authority + b"Content-Length: invalid\r\n", 400, b"400 Bad Request"),
        (
            authority + b"Invalid Header: synthetic\r\n",
            400,
            b"400 Bad Request: invalid header name",
        ),
        (authority + b"Transfer-Encoding: invalid\r\n", 501, b"Unsupported transfer encoding"),
        (
            authority
            + b"X-Oversized: synthetic-non-reflectable-marker-"
            + b"a" * (32 * 1024)
            + b"\r\n",
            431,
            b"431 Request Header Fields Too Large",
        ),
    )
    for family in (socket.AF_INET, socket.AF_INET6):
        addresses = socket.getaddrinfo(host, 443, family, socket.SOCK_STREAM)
        assert addresses, f"no DNS address for {family.name}"
        for headers, status, body in cases:
            with socket.socket(family, socket.SOCK_STREAM) as connection:
                connection.settimeout(5)
                connection.connect(addresses[0][4])
                with context.wrap_socket(connection, server_hostname=host) as tls:
                    # Closure must follow parser rejection, without a Connection: close request.
                    tls.sendall(b"GET /api/v1/status HTTP/1.1\r\n" + headers + b"\r\n")
                    with http.client.HTTPResponse(tls) as response:
                        response.begin()
                        assert response.status == status
                        assert response.getheader("Content-Type") == "text/plain; charset=utf-8"
                        assert response.getheader("Connection", "").lower() == "close"
                        assert response.read(121) == body
                        assert response.read(1) == b""
                    assert tls.recv(1) == b""
    with httpx.Client(verify=context, timeout=5, follow_redirects=False) as client:
        recovered = client.get(candidate_url + "/api/v1/status")
        assert recovered.status_code == 200
        assert recovered.json()["version"] == os.environ["R001_EXPECTED_BUILD_VERSION"]
        assert_protected(recovered)


def test_routed_authority_and_framing_errors_keep_headers(candidate_url: str) -> None:
    host = candidate_url.removeprefix("https://")
    context = ssl.create_default_context(cafile=os.environ["R001_TEST_CA"])
    cases = (
        b"Host: outside.invalid\r\nConnection: close\r\n\r\n",
        f"Host: {host}\r\n".encode()
        + b"Content-Length: 0\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n0\r\n\r\n",
    )
    for family in (socket.AF_INET, socket.AF_INET6):
        addresses = socket.getaddrinfo(host, 443, family, socket.SOCK_STREAM)
        assert addresses
        for request in cases:
            with socket.socket(family, socket.SOCK_STREAM) as connection:
                connection.settimeout(5)
                connection.connect(addresses[0][4])
                with context.wrap_socket(connection, server_hostname=host) as tls:
                    tls.sendall(b"GET /api/v1/status HTTP/1.1\r\n" + request)
                    with http.client.HTTPResponse(tls) as response:
                        response.begin()
                        assert response.status == 400
                        assert response.getheader("Cache-Control") == "no-store"
                        assert (
                            response.getheader("Strict-Transport-Security")
                            == "max-age=31536000; includeSubDomains"
                        )
                        assert response.getheader("X-Content-Type-Options") == "nosniff"
                        assert response.getheader("Referrer-Policy") == "no-referrer"
                        for directive in (
                            "object-src 'none'",
                            "base-uri 'none'",
                            "frame-ancestors 'none'",
                        ):
                            assert directive in response.getheader("Content-Security-Policy", "")
                        assert json.loads(response.read(121)) == {
                            "code": "bad_request",
                            "message": "Invalid request",
                        }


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
