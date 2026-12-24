"""Read-only negative checks against the explicitly authorized packaged candidate."""

import os
import ssl

import httpx
import pytest

pytestmark = pytest.mark.e2e


def test_packaged_auth_route_denies_unauthenticated_requests(candidate_url: str) -> None:
    context = ssl.create_default_context(cafile=os.environ["R001_TEST_CA"])
    with httpx.Client(verify=context, timeout=5.0, trust_env=False) as client:
        initial = client.get(candidate_url + "/api/v1/status")
        assert initial.status_code == 200
        assert initial.json()["version"] == os.environ["R001_EXPECTED_BUILD_VERSION"]
        denied = client.get(candidate_url + "/api/v1/session")
        assert denied.status_code == 401 and denied.json()["code"] == "unauthenticated"
        assert denied.headers["cache-control"] == "no-store"
        assert "set-cookie" not in denied.headers
        wrong_origin = client.post(
            candidate_url + "/api/v1/session/activity",
            headers={"Origin": "https://unrelated.home.arpa", "X-R002-Request": "1"},
        )
        assert wrong_origin.status_code == 400
        assert wrong_origin.json()["code"] == "bad_request"
        assert not wrong_origin.headers.get("access-control-allow-origin")
        assert client.get(candidate_url + "/api/v1/status").status_code == 200
