"""Build the approved R002 password blocklist from a verified local source."""

from __future__ import annotations

import argparse
import os
import tempfile
import unicodedata
from hashlib import sha256
from io import BytesIO
from itertools import islice
from pathlib import Path

from martial_arts_tracker.password_policy import (
    ARTIFACT_COUNT,
    ARTIFACT_SHA256,
    PolicyError,
)
from martial_arts_tracker.password_policy import validate_artifact as validate_artifact

SOURCE_MAX_BYTES = 96 * 1024**2
SOURCE_SHA256 = "c95989fecfae9c91aa9f5c730344d5cabd6335bb094c9c60aba16bf1742a72fe"
QUALIFYING_COUNT = 141_032
UNICODE_VERSION = "15.1.0"


def read_source(path: Path, *, max_bytes: int, expected_sha256: str) -> bytes:
    with path.open("rb") as stream:
        source = stream.read(max_bytes + 1)
    if not 0 < len(source) <= max_bytes:
        raise PolicyError("source size outside policy bounds")
    if sha256(source).hexdigest() != expected_sha256:
        raise PolicyError("source digest does not match approved input")
    return source


def _eligible(record: bytes) -> bool:
    if not 15 <= len(record) <= 512:
        return False
    try:
        value = record.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return False
    return 15 <= len(value) <= 128 and all(unicodedata.category(char) != "Cc" for char in value)


def derive(source: bytes, *, count: int) -> tuple[bytes, int]:
    distinct: dict[bytes, None] = {}
    for line in BytesIO(source):
        record = line.removesuffix(b"\n").removesuffix(b"\r")
        if _eligible(record):
            distinct.setdefault(record, None)
    if len(distinct) < count:
        raise PolicyError("insufficient distinct eligible source records")
    digests = (sha256(record).hexdigest().encode("ascii") for record in islice(distinct, count))
    return b"".join(digest + b"\n" for digest in digests), len(distinct)


def _publish(output: Path, artifact: bytes) -> None:
    staged: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as stream:
            staged = Path(stream.name)
            stream.write(artifact)
            stream.flush()
            os.fchmod(stream.fileno(), 0o644)
            os.fsync(stream.fileno())
        os.replace(staged, output)
        staged = None
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", type=Path, required=True, help="Verified publisher file kept locally"
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="Destination for digest-only lookup"
    )
    args = parser.parse_args()
    try:
        if unicodedata.unidata_version != UNICODE_VERSION:
            raise PolicyError("incorrect toolchain Unicode version")
        if args.source.resolve() == args.output.resolve():
            raise PolicyError("source and output must differ")
        source = read_source(args.source, max_bytes=SOURCE_MAX_BYTES, expected_sha256=SOURCE_SHA256)
        artifact, qualifying = derive(source, count=ARTIFACT_COUNT)
        if qualifying != QUALIFYING_COUNT:
            raise PolicyError("qualifying record count differs from approved evidence")
        validate_artifact(artifact, count=ARTIFACT_COUNT, expected_sha256=ARTIFACT_SHA256)
        _publish(args.output, artifact)
    except PolicyError as exc:
        parser.exit(1, f"Password policy generation failed: {exc}\n")
    except OSError:
        parser.exit(1, "Password policy source or destination unavailable\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
