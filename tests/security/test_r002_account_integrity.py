"""The authenticated manifest is accepted only with the exact approved shape."""

import json
from hashlib import sha256
from hmac import digest

import pytest

from martial_arts_tracker.accounts import AccountStateError, decode_manifest, encode_manifest

KEY = b"K" * 32
INSTALLATION = "cdbd829b-2578-4fe4-8d30-1b3d26cb984b"


def proof(payload: bytes) -> bytes:
    return digest(KEY, b"r002-account-state-v1\0" + INSTALLATION.encode() + b"\0" + payload, sha256)


def test_empty_manifest_binding_and_roundtrip() -> None:
    payload = (
        b'{"format_version":1,"installation_id":"cdbd829b-2578-4fe4-8d30-1b3d26cb984b",'
        b'"instructor":null,"recovery_pending_roles":[],"student":null}'
    )
    manifest = decode_manifest(payload, proof(payload), INSTALLATION, KEY)
    assert encode_manifest(manifest, KEY) == (payload, proof(payload))

    for body, mac, installation, key in [
        (payload + b" ", proof(payload), INSTALLATION, KEY),
        (payload, b"a" * 32, INSTALLATION, KEY),
        (payload, proof(payload), "caaa829b-2578-4fe4-8d30-1b3d26cb984b", KEY),
        (payload, proof(payload), INSTALLATION, b"x" * 32),
    ]:
        with pytest.raises(AccountStateError):
            decode_manifest(body, mac, installation, key)


@pytest.mark.parametrize(
    "change",
    [
        {"format_version": True},
        {"unexpected": 1},
        {"student": {}},
        {"recovery_pending_roles": ["student"]},
    ],
)
def test_authenticated_malformed_payload_is_rejected(change: dict[str, object]) -> None:
    value = dict(
        format_version=1,
        installation_id=INSTALLATION,
        instructor=None,
        recovery_pending_roles=[],
        student=None,
    )
    value.update(change)
    payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    with pytest.raises(AccountStateError):
        decode_manifest(payload, proof(payload), INSTALLATION, KEY)


def test_bounded_encoded_credentials_reject_noncanonical_values() -> None:
    from martial_arts_tracker.accounts import decode_opaque

    for value, size in [("!" * 22, 16), ("A" * 21 + "B", 16), ("A" * 21, 16)]:
        with pytest.raises(AccountStateError):
            decode_opaque(value, size)


@pytest.mark.parametrize(
    "change",
    [
        {"account_id": "cdbd829b-2578-11e4-8d30-1b3d26cb984b"},
        {"account_id": 42},
        {"role": "instructor"},
        {"active": 1},
        {"updated_at": "garbage"},
        {"created_at": 42},
        {"auth_revision": 2**63},
        {"credential": {"scheme": "unknown", "salt": "x", "verifier": "z"}},
    ],
)
def test_malformed_authenticated_slot_defaults_closed(change: dict[str, object]) -> None:
    account = {
        "account_id": "cdbd829b-2578-4fe4-8d30-1b3d26cb984b",
        "username": "student-test",
        "role": "student",
        "active": True,
        "auth_revision": 1,
        "created_at": "2026-12-24T00:00:00Z",
        "updated_at": "2026-12-24T00:00:00Z",
        "credential": {"scheme": "scrypt-v1", "salt": "A" * 22, "verifier": "A" * 43},
        **change,
    }
    payload = json.dumps(
        {
            "format_version": 1,
            "installation_id": INSTALLATION,
            "instructor": None,
            "recovery_pending_roles": [],
            "student": account,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    with pytest.raises(AccountStateError):
        decode_manifest(payload, proof(payload), INSTALLATION, KEY)


def test_duplicate_json_field_rejected_even_with_valid_proof() -> None:
    payload = b'{"format_version":1,"format_version":1}'
    with pytest.raises(AccountStateError, match="invalid account"):
        decode_manifest(payload, proof(payload), INSTALLATION, KEY)
