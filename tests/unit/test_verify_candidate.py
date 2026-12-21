from datetime import UTC, datetime, timedelta

import pytest

from scripts.verify_candidate import GateError, check_freshness


def test_live_advisory_retrieval_must_be_from_gate_run() -> None:
    now = datetime.now(UTC)
    record = {"retrieved_at": now.isoformat(), "source": "https://pypi.org", "live": True}
    check_freshness(record, now - timedelta(seconds=1), now + timedelta(seconds=1))
    with pytest.raises(GateError):
        check_freshness(record, now + timedelta(seconds=2), now + timedelta(seconds=3))
    record["live"] = False
    with pytest.raises(GateError):
        check_freshness(record, now - timedelta(seconds=1), now + timedelta(seconds=1))


def test_expired_database_and_future_publication_fail() -> None:
    now = datetime.now(UTC)
    record = {
        "retrieved_at": now.isoformat(),
        "source": "official Trivy vulnerability database",
        "live": True,
        "expires_at": (now - timedelta(seconds=1)).isoformat(),
    }
    with pytest.raises(GateError):
        check_freshness(record, now - timedelta(seconds=2), now + timedelta(seconds=2))
    record["expires_at"] = (now + timedelta(days=1)).isoformat()
    record["updated_at"] = (now + timedelta(days=1)).isoformat()
    with pytest.raises(GateError):
        check_freshness(record, now - timedelta(seconds=2), now + timedelta(seconds=2))
