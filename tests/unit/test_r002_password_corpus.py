"""Offline password-policy generator tests using synthetic entries only."""

from hashlib import sha256
from pathlib import Path

import pytest

from scripts import build_password_policy as policy


def test_derivation_preserves_rank_and_exact_utf8() -> None:
    first = b"  a synthetic rank-one phrase  "
    second = "Synthétique phrase classée".encode()
    third = b"Another synthetic phrase"
    source = b"\r\n".join(
        [b"short", first, b"contains-a-control\x00", second, first, b"invalid\xffencoding", third]
    )

    artifact, count = policy.derive(source, count=2)

    assert count == 3
    assert artifact == b"".join(
        sha256(entry).hexdigest().encode() + b"\n" for entry in (first, second)
    )
    assert (artifact, count) == policy.derive(source, count=2)


def test_derivation_rejects_insufficient_distinct_eligible_entries() -> None:
    with pytest.raises(policy.PolicyError, match="insufficient"):
        policy.derive(b"synthetic exact password\nsynthetic exact password\n", count=2)


def test_only_policy_length_and_encoding_qualify() -> None:
    valid = b"a" * 15
    wide = ("🟢" * 128).encode()
    source = b"\n".join([b"x" * 14, valid, b"x" * 129, wide, ("🟠" * 129).encode()])
    _, qualified = policy.derive(source, count=2)
    assert qualified == 2


@pytest.mark.parametrize("copy", [b"garbage\n", b"A" * 64 + b"\n", b"a" * 64])
def test_validator_rejects_malformed_output(copy: bytes) -> None:
    with pytest.raises(policy.PolicyError):
        policy.validate_artifact(copy, count=1, expected_sha256=sha256(copy).hexdigest())


def test_validator_rejects_duplicates_and_wrong_identity() -> None:
    first = b"a" * 64 + b"\n"
    second = b"b" * 64 + b"\n"
    duplicate = first + first
    with pytest.raises(policy.PolicyError):
        policy.validate_artifact(duplicate, count=2, expected_sha256=sha256(duplicate).hexdigest())
    with pytest.raises(policy.PolicyError):
        policy.validate_artifact(
            first + second, count=2, expected_sha256=sha256(duplicate).hexdigest()
        )


def test_source_identity_verified_before_generation(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_bytes(b"synthetic source material\n")
    with pytest.raises(policy.PolicyError, match="source digest"):
        policy.read_source(source, max_bytes=64, expected_sha256="a" * 64)
    with pytest.raises(policy.PolicyError, match="source size"):
        policy.read_source(source, max_bytes=8, expected_sha256="a" * 64)


def test_generator_publishes_only_verified_output(tmp_path: Path, monkeypatch) -> None:
    import sys
    import unicodedata

    raw = b"synthetic acceptable input\n"
    source = tmp_path / "source.txt"
    output = tmp_path / "lookup"
    source.write_bytes(raw)
    generated, _ = policy.derive(raw, count=1)
    output.write_bytes(b"old lookup")
    monkeypatch.setattr(policy, "UNICODE_VERSION", unicodedata.unidata_version)
    monkeypatch.setattr(policy, "SOURCE_SHA256", sha256(raw).hexdigest())
    monkeypatch.setattr(policy, "ARTIFACT_COUNT", 1)
    monkeypatch.setattr(policy, "QUALIFYING_COUNT", 1)
    monkeypatch.setattr(policy, "ARTIFACT_SHA256", sha256(generated).hexdigest())
    monkeypatch.setattr(
        sys, "argv", ["build_password_policy", "--source", str(source), "--output", str(output)]
    )
    assert policy.main() == 0
    assert output.read_bytes() == generated
    source.write_bytes(b"unverified contents")
    with pytest.raises(SystemExit) as failure:
        policy.main()
    assert failure.value.code == 1
    assert output.read_bytes() == generated
    source.unlink()
    with pytest.raises(SystemExit):
        policy.main()


def test_generator_refuses_mismatched_toolchain_and_same_path(tmp_path: Path, monkeypatch) -> None:
    import sys
    import unicodedata

    source = tmp_path / "source.txt"
    monkeypatch.setattr(
        sys, "argv", ["build_password_policy", "--source", str(source), "--output", str(source)]
    )
    monkeypatch.setattr(policy, "UNICODE_VERSION", "wrong")
    with pytest.raises(SystemExit):
        policy.main()
    monkeypatch.setattr(policy, "UNICODE_VERSION", unicodedata.unidata_version)
    with pytest.raises(SystemExit):
        policy.main()
