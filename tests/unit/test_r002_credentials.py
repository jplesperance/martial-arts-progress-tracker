"""Validate bounded credentials with synthetic password inputs."""

import pytest

from martial_arts_tracker.accounts import (
    PasswordError,
    derive_credential,
    validate_password,
    verify_password,
)


@pytest.mark.parametrize(
    "candidate",
    [
        "ＭＡＲＴＩＡＬ arts__progress-tracker!",
        "Martial arts_progress tracker 12345",
        " long-useR_Name 123 ",
    ],
)
def test_context_variants(candidate: str) -> None:
    if candidate.endswith("!"):
        assert validate_password(candidate, "long-username", frozenset()) == candidate.encode()
    else:
        with pytest.raises(PasswordError):
            validate_password(candidate, "long-username", frozenset())


def test_preserve_exact_password_bytes_for_verification() -> None:
    clear = " A synthetic é passphrase ".encode()
    first = derive_credential(clear)
    second = derive_credential(clear)
    assert first.salt != second.salt
    assert verify_password(clear, first)
    assert not verify_password(clear.strip(), first)


def test_packaged_lookup_is_pinned_and_selected_input_is_blocked(tmp_path) -> None:
    from hashlib import sha256

    from martial_arts_tracker.password_policy import ARTIFACT_COUNT, PolicyError, load_blocklist

    assert len(load_blocklist()) == ARTIFACT_COUNT
    with pytest.raises(PolicyError):
        load_blocklist(tmp_path / "missing")
    candidate = "A synthetic exact blocked value"
    with pytest.raises(PasswordError):
        validate_password(candidate, "student", frozenset({sha256(candidate.encode()).digest()}))


@pytest.mark.parametrize(
    "value", ["short", "synthetic control\nchar", "synthetic invalid surrogate\ud800"]
)
def test_password_policy_rejects_length_control_and_invalid_utf8(value: str) -> None:
    with pytest.raises(PasswordError):
        validate_password(value, "student", frozenset())
