"""Bounded local password verification and authenticated account manifests."""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import re
import secrets
import unicodedata
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from martial_arts_tracker.config import AUTHORITY

MAX_REVISION = 2**63 - 1
MAX_PAYLOAD = 16_384
SCHEME = "scrypt-v1"
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{2,31}", flags=re.ASCII)
_DIGIT_SUFFIX = re.compile(r"[0-9]{1,6}", flags=re.ASCII)


class AccountStateError(ValueError):
    """The stored account state cannot be authenticated or interpreted."""


class PasswordError(ValueError):
    """The requested password does not meet policy."""


class Role(StrEnum):
    STUDENT = "student"
    INSTRUCTOR = "instructor"


@dataclass(frozen=True, slots=True)
class Credential:
    scheme: str
    salt: str
    verifier: str


@dataclass(frozen=True, slots=True)
class LocalAccount:
    account_id: str
    username: str
    role: Role
    active: bool
    auth_revision: int
    created_at: str
    updated_at: str
    credential: Credential


@dataclass(frozen=True, slots=True)
class Manifest:
    format_version: int
    installation_id: str
    student: LocalAccount | None
    instructor: LocalAccount | None
    recovery_pending_roles: tuple[Role, ...] = ()


def canonical_username(username: str) -> str:
    if _NAME.fullmatch(username) is None:
        raise ValueError("invalid username")
    return username.lower()


def _password_bytes(value: str, *, minimum: int) -> bytes:
    if not minimum <= len(value) <= 128 or any(unicodedata.category(c) == "Cc" for c in value):
        raise PasswordError("password outside policy")
    try:
        raw = value.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise PasswordError("password outside policy") from exc
    if len(raw) > 512:
        raise PasswordError("password outside policy")
    return raw


def login_password_bytes(value: str) -> bytes:
    """Bound submitted credentials without enforcing a new-password policy."""
    return _password_bytes(value, minimum=1)


def _context(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return "".join(c for c in normalized if not c.isspace() and c not in "._-")


def validate_password(value: str, username: str, blocklist: frozenset[bytes]) -> bytes:
    raw = _password_bytes(value, minimum=15)
    normalized = _context(value)
    for item in (username, AUTHORITY, "Martial Arts Progress Tracker"):
        context = _context(item)
        if normalized == context or (
            normalized.startswith(context) and _DIGIT_SUFFIX.fullmatch(normalized[len(context) :])
        ):
            raise PasswordError("password outside policy")
    if hashlib.sha256(raw).digest() in blocklist:
        raise PasswordError("password outside policy")
    return raw


def encode_opaque(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def decode_opaque(value: str, size: int) -> bytes:
    if len(value) != (size * 8 + 5) // 6 or not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise AccountStateError("invalid encoded field")
    try:
        decoded = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except (ValueError, binascii.Error) as exc:
        raise AccountStateError("invalid encoded field") from exc
    if len(decoded) != size or encode_opaque(decoded) != value:
        raise AccountStateError("invalid encoded field")
    return decoded


def _derive(password: bytes, salt: bytes) -> bytes:
    return hashlib.scrypt(password, salt=salt, n=32768, r=8, p=3, maxmem=64 * 1024**2, dklen=32)


def derive_credential(password: bytes) -> Credential:
    salt = secrets.token_bytes(16)
    return Credential(SCHEME, encode_opaque(salt), encode_opaque(_derive(password, salt)))


def verify_password(password: bytes, credential: Credential) -> bool:
    if credential.scheme != SCHEME:
        raise AccountStateError("invalid credential scheme")
    salt = decode_opaque(credential.salt, 16)
    expected = decode_opaque(credential.verifier, 32)
    return hmac.compare_digest(_derive(password, salt), expected)


def _tag(payload: bytes, installation_id: str, key: bytes) -> bytes:
    if len(key) != 32:
        raise AccountStateError("invalid account state key")
    binding = b"r002-account-state-v1\0" + installation_id.encode("ascii") + b"\0"
    return hmac.digest(key, binding + payload, "sha256")


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )


def _object(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for field, value in items:
        if field in result:
            raise AccountStateError("duplicate manifest field")
        result[field] = value
    return result


def _utc(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        when = datetime.fromisoformat(value)
        return when.tzinfo is not None and when.utcoffset() == UTC.utcoffset(when)
    except ValueError:
        return False


def _account(value: Any, role: Role) -> LocalAccount | None:
    if value is None:
        return None
    fields = {
        "account_id",
        "username",
        "role",
        "active",
        "auth_revision",
        "created_at",
        "updated_at",
        "credential",
    }
    if not isinstance(value, dict) or value.keys() != fields:
        raise AccountStateError("invalid account fields")
    account_id = value["account_id"]
    if not isinstance(account_id, str):
        raise AccountStateError("invalid account identity")
    parsed = UUID(account_id)
    if parsed.version != 4 or str(parsed) != account_id:
        raise AccountStateError("invalid account identity")
    if (
        not isinstance(value["username"], str)
        or canonical_username(value["username"]) != value["username"]
        or value["role"] != role
        or type(value["active"]) is not bool
        or type(value["auth_revision"]) is not int
        or not 1 <= value["auth_revision"] <= MAX_REVISION
        or not _utc(value["created_at"])
        or not _utc(value["updated_at"])
    ):
        raise AccountStateError("invalid account values")
    proof = value["credential"]
    if (
        not isinstance(proof, dict)
        or proof.keys() != {"scheme", "salt", "verifier"}
        or any(not isinstance(item, str) for item in proof.values())
        or proof["scheme"] != SCHEME
    ):
        raise AccountStateError("invalid credential format")
    decode_opaque(proof["salt"], 16)
    decode_opaque(proof["verifier"], 32)
    return LocalAccount(
        account_id,
        value["username"],
        role,
        value["active"],
        value["auth_revision"],
        value["created_at"],
        value["updated_at"],
        Credential(SCHEME, proof["salt"], proof["verifier"]),
    )


def decode_manifest(payload: bytes, mac: bytes, installation_id: str, key: bytes) -> Manifest:
    if (
        not isinstance(payload, bytes)
        or not 1 <= len(payload) <= MAX_PAYLOAD
        or not isinstance(mac, bytes)
        or len(mac) != 32
        or not hmac.compare_digest(_tag(payload, installation_id, key), mac)
    ):
        raise AccountStateError("account state authentication failed")
    try:
        fields = {
            "format_version",
            "installation_id",
            "student",
            "instructor",
            "recovery_pending_roles",
        }
        value = json.loads(payload.decode("utf-8"), object_pairs_hook=_object)
        if (
            not isinstance(value, dict)
            or value.keys() != fields
            or type(value["format_version"]) is not int
            or value["format_version"] != 1
            or value["installation_id"] != installation_id
            or _canonical(value) != payload
        ):
            raise AccountStateError("invalid account manifest")
        student = _account(value["student"], Role.STUDENT)
        instructor = _account(value["instructor"], Role.INSTRUCTOR)
        if (
            student
            and instructor
            and (
                student.account_id == instructor.account_id
                or student.username == instructor.username
            )
        ):
            raise AccountStateError("duplicate account identity")
        occupied = {account.role for account in (student, instructor) if account}
        pending = value["recovery_pending_roles"]
        if not isinstance(pending, list) or len(pending) > 2:
            raise AccountStateError("invalid recovery roles")
        roles = tuple(Role(role) for role in pending)
        if tuple(sorted(set(roles))) != roles or not set(roles) <= occupied:
            raise AccountStateError("invalid recovery roles")
    except (ValueError, TypeError, RecursionError) as exc:
        raise AccountStateError("invalid account manifest") from exc
    return Manifest(1, installation_id, student, instructor, roles)


def encode_manifest(manifest: Manifest, key: bytes) -> tuple[bytes, bytes]:
    payload = _canonical(asdict(manifest))
    mac = _tag(payload, manifest.installation_id, key)
    decode_manifest(payload, mac, manifest.installation_id, key)
    return payload, mac
