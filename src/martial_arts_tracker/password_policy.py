"""Verify and load the bounded offline password policy artifact."""

import hashlib
import re
from pathlib import Path

ARTIFACT_COUNT = 3_000
ARTIFACT_SHA256 = "82c75ea168b2813185708c4c36eea5d936b87164b6b83091f1a29a43070f90c0"
ARTIFACT_PATH = Path(__file__).resolve().parents[2] / "deploy" / "password-policy" / "lookup.sha256"
_DIGEST_LINE = re.compile(rb"[0-9a-f]{64}\n")


class PolicyError(ValueError):
    """The password lookup is unavailable or invalid."""


def validate_artifact(artifact: bytes, *, count: int, expected_sha256: str) -> frozenset[bytes]:
    if len(artifact) != count * 65 or hashlib.sha256(artifact).hexdigest() != expected_sha256:
        raise PolicyError("lookup size or digest does not match approved artifact")
    lines = artifact.splitlines(keepends=True)
    if len(lines) != count or any(_DIGEST_LINE.fullmatch(line) is None for line in lines):
        raise PolicyError("invalid lookup record")
    digests = frozenset(bytes.fromhex(line[:-1].decode("ascii")) for line in lines)
    if len(digests) != count:
        raise PolicyError("duplicate lookup record")
    return digests


def load_blocklist(path: Path = ARTIFACT_PATH) -> frozenset[bytes]:
    try:
        with path.open("rb") as lookup:
            data = lookup.read(ARTIFACT_COUNT * 65 + 1)
    except OSError as exc:
        raise PolicyError("password lookup unavailable") from exc
    return validate_artifact(data, count=ARTIFACT_COUNT, expected_sha256=ARTIFACT_SHA256)
