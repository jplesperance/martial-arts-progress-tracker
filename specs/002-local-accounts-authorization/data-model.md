# Data model — R002 local accounts and authorization foundation

**Status:** Proposed Phase 1 design. [Approved specification](spec.md), [research D01–D04](research.md) and [ADR-019](../../docs/adr/019-r002-local-account-and-session-security.md) are authoritative inputs. Field names below are the proposed canonical representation for implementation tasks and test evidence. Current R001 data remains unchanged until authorized migration.

## Persistent storage and revision

The existing protected SQLite database remains application-owned. Preserve `installation.singleton_id` (integer primary key, exactly 1), `installation.installation_id` (canonical UUID string, unique and configured), `installation.initialized_at` (UTC timestamp) and Alembic-owned `alembic_version.version_num`. `0001_foundation` remains immutable. Proposed `0002_local_accounts` adds `account_state`, initialized with an authenticated empty manifest. Exact new head, schema, constraints, installation identity, account-state authentication and payload invariants must be validated. Normal start opens existing storage only. No implicit migration, account creation or key replacement.

| Table.field | Type / constraint | Meaning |
| --- | --- | --- |
| `account_state.singleton_id` | INTEGER PRIMARY KEY, CHECK = 1 | Exactly one mandatory state row. Absence, extra rows or schema mismatch is invalid. |
| `account_state.format_version` | INTEGER NOT NULL, CHECK = 1 | Current account manifest format. Unknown format fails closed. |
| `account_state.payload` | BLOB NOT NULL, 1–16,384 bytes | Exact canonical UTF-8 JSON bytes representing complete installation account security state. |
| `account_state.mac` | BLOB NOT NULL, CHECK length = 32 | HMAC-SHA256 of authenticated state and domain/installation binding. |

Use parameter-bound statements, foreign key enablement, DELETE journal, FULL sync and existing two-second SQLite busy timeout. Validate actual columns, checks, exact table scope and schema drift. The HMAC protects authority-bearing logical fields; SQLite constraints and filesystem controls preserve consistency. Use `BEGIN IMMEDIATE` on mutation, retain previous valid state on failures, never rewrite unauthenticated input. Session check and any affected durable protected operation must authorize the current verified state in the same transaction. No new style, membership, grade, recording or practice tables in R002.

## Account manifest (authenticated payload)

Authenticate `b"r002-account-state-v1\x00" + verified_installation_id_ascii + b"\x00" + payload` with the separately protected 32-byte key. Check bounded row types/length and constant-time MAC before parsing. Serialize exact deterministic JSON with sorted keys, compact separators and ASCII escapes, UTF-8; reject noncanonical representation, duplicate/unknown keys, invalid UTF-8, unexpected types, out-of-range values or malformed roles. The key and raw password are never included in payload. Nullable role slots are explicit. Account state read/verify is required on every account/authorization lookup.

| Logical field | Type / invariant | Meaning |
| --- | --- | --- |
| `format_version` | integer, exactly 1 | Authenticated representation version, matches outer format. |
| `installation_id` | string UUID, exactly verified installation identity | Bind state to installation. |
| `student` | null or `LocalAccount` | One student role slot. |
| `instructor` | null or `LocalAccount` | One instructor role slot. |
| `recovery_pending_roles` | array of distinct zero to two occupied role names in canonical sorted order | Known older-state recovery requires explicit reconciliation of named slots before normal service. Empty during ordinary operation. |

Slot object (`LocalAccount`):

| Field | Type / invariant | Meaning |
| --- | --- | --- |
| `account_id` | canonical UUID v4 string, unique across populated slots, immutable | Stable account identity for future trusted resource relationships. |
| `username` | 3–32 lower ASCII letters/digits/`._-`, starts with letter/digit, unique across slots, immutable | Canonical login name; equivalent valid uppercase ASCII input maps to same lowercase form. Reject invalid whitespace/control/unicode usernames. |
| `role` | exact `student` or `instructor`, immutable and equal to slot key | Trusted assigned role. One of each maximum even when disabled. |
| `active` | boolean | Eligibility for login and current protected access. |
| `auth_revision` | integer 1–2^63−1, monotonic on successful credential/status change | Binds live sessions and stale mutations to current account security state. Reject overflow instead of wrapping. |
| `created_at` | UTC ISO-8601 timestamp | Provenance of first provisioning. |
| `updated_at` | UTC ISO-8601 timestamp | Most recent approved change. Informational, not an authorization or expiry clock. |
| `credential` | exact object with fields below | Protected password verification information only. |

Credential object:

| Field | Type / invariant | Meaning |
| --- | --- | --- |
| `scheme` | fixed string `scrypt-v1` | Implies exactly N=32768, r=8, p=3, maxmem=64 MiB, dklen=32. Never accept unbounded database-controlled parameters. |
| `salt` | canonical base64url without padding encoding of exactly 16 random bytes | New salt for each password provisioning/change/reset/reconciliation. |
| `verifier` | canonical base64url without padding encoding of exactly 32 derived bytes | Derived value, compare in constant time after permitted KDF. Never return it to application clients or logs. |

Allowed transitions:

| Operation | Preconditions | Atomic result |
| --- | --- | --- |
| `create(role, username, password)` | Authorized server-local operator; role empty; canonical username unused, password policy passes, state valid | Populate only that role, random ID and salt, `auth_revision=1`, active, timestamps. Alternate role unchanged; duplicate/third/disabled-slot replacement fails. |
| `change-password` | Verified active session, current credential passes, new policy passes, current revision matches at commit | Replace verifier/salt, increment revision, invalidate all prior sessions for that account only. |
| `reset-password(role)` | Authorized operator, occupied slot, new policy passes, expected revision rechecked | Same identity/role/active state, fresh salt/value, revision increases. |
| `disable(role)` | Authorized operator, occupied active slot | Disable and increment revision; session access denied; retains slot. Already disabled is explicit conflict/no mutation. |
| `enable(role)` | Authorized operator, occupied inactive slot | Activate and increment revision; fresh sign-in. Already active is conflict/no mutation. |
| `restore_recovery` | Authorized stopped-service recovery from a compatible authenticated copy, under exclusive maintenance | Set `recovery_pending_roles` to all occupied roles in the staged copy, authenticate and verify the updated state, then atomically publish. Block normal startup until those roles are reconciled. |
| `reconcile(role, active or disabled)` | Authorized operator with role pending; deliberate status recheck and fresh password policy | Preserve identity/role, reset credential, set chosen status, increment revision, remove role from pending set. Once all reviewed, normal guarded start permitted. |

All operations preserve other slot state and stable role IDs. No account deletion, normal role reassignment, username rename or extra account in R002. Empty slots can be provisioned independently; exactly two after provisioning. Invalid/failed/ambiguous attempts do not create partial accounts or old-password access. Verify revision and authenticated current state after expensive verification, before atomic update or session admission. `BEGIN IMMEDIATE` serializes writes and avoids read-check-write gaps. Respect a consistent synchronization order: acquire the shared maintenance context for the operation, prompt and derive outside database transactions, keep the independent KDF lock only during expensive derivation, then release it. Read a short verified snapshot before hashing and recheck the exact state/revision before the final immediate transaction commits. If a session-registry lock is needed at that commit point, acquire it only under the short storage transaction, and release promptly. No code path waits for SQLite or KDF while holding the registry lock. Never hold a transaction while waiting on terminal input or costly hashing. Fail or retry safely within documented bounds. Before publication, interruption leaves the existing live store untouched. After publication, interruption leaves a restored store already gated by its authenticated pending-role markers. Refuse startup on unverifiable state and reconcile every marked role before startup. A verified empty manifest has no accounts to reconcile. External backup restoration belongs to R011; R002 supplies the known recovery boundary and simulated verification. Genuine older-state replay without a known recovery event remains a residual risk for G02.

## Protected host key and password-policy artifact

| Field / artifact | Constraint | Meaning |
| --- | --- | --- |
| `R002_ACCOUNT_KEY_FILE` | absolute validated host file path, regular file, one link, protected parent outside data volume, owner service UID 10001 mode 0400 | Non-secret path in strict operator profile; explicit host generation of exactly 32 CSPRNG bytes; app-only read-only bind at `/run/r002-account-key`. No key bytes in env/log/argv/repo. |
| Integrity key bytes | exactly 32 bytes, independently generated, never reused for TLS, password salt or evidence | Required before init/migrate or authenticated service. Missing/invalid/wrong key blocks start/operations. Keep separate protected recovery copy. Follow the [stopped-service key recovery procedure](contracts/operations.md#account-integrity-key-recovery). Suspected compromise or absence of a trusted key and state pair blocks startup. |
| Offline password-policy list | exact approved artifact with version/source digest/license and exactly 3,000 distinct ranked valid-policy-length SHA-256 digests for the selected R002 pin, 195,000 bytes and strict parser per [research D01](research.md#d01--local-authentication-and-credential-policy) | Reject listed passwords at provisioning/reset/change. No raw breached credential pairs, no runtime network. Apply [D01 context checks](research.md#d01--local-authentication-and-credential-policy) when setting new passwords, including reconciliation. Normalize only context comparisons and preserve exact submitted UTF-8 for lookup and verification. Verify artifact identity and fail closed if invalid. |

## Ephemeral runtime session and abuse state

These are in-memory, single-worker structures only. No session/token entries in the persistent database, logs, exports or backup. A protected credential is a 32-random-byte base64url token stored only in the secure browser cookie; registry uses its SHA-256 digest.

| Entity.field | Type / invariant | Meaning |
| --- | --- | --- |
| `Session.token_digest` | 32 bytes, unique registry key | Session lookup without storing the cookie value. |
| `Session.account_id` | canonical account UUID | Current trusted account binding. |
| `Session.role` | `student` or `instructor` | Verified role at admission, rechecked against current state. |
| `Session.auth_revision` | positive int | Exact bound credential revision; mismatch rejects/revokes. |
| `Session.issued_mono` | monotonic timestamp seconds | Absolute age starts once at successful login. |
| `Session.last_activity_mono` | monotonic timestamp seconds >= issued | Update only after authenticated CSRF-protected activity while session valid; no autonomous poll. |
| `Session.csrf_token` | independent 32 random bytes as canonical 43-character base64url | Server-held synchronizer proof, provided only to authenticated same-origin session view. Not a bearer authentication credential. |
| `FailureWindow.failed_at` | bounded monotonic timestamps, at most five | Shared invalid credential attempt window across login/current password. |
| `FailureWindow.blocked_until` | monotonic deadline or absent | Fixed 60-second cooldown after fifth failed check within 60 seconds; blocked requests never extend. |
| KDF lock | protected nonblocking file lock, one operation across app/operator | Maximum one expensive verification/derivation; 429 or local conflict if busy. |

Session states: absent → active after verified credential admission; active → revoked on logout or account revision/status change, or expired at exact elapsed boundary; service restart/replacement clears all state. Denied access does not extend expiry. `GET session` is passive. At most 16 live sessions per account after purge; reject extra (429). Session keys/proofs and runtime clocks are server-generated, never supplied by client. Routine live account management affects only that account. A previous token never regains access after any service restart. Known recovery blocks until reconciliation.

## Reusable permission facts (transient)

| Field | Source/invariant |
| --- | --- |
| `Principal.account_id`, `Principal.role`, `Principal.auth_revision` | Verified current session and validated authenticated account state only. |
| `PermissionRequest.action` | Explicit enum from protected server operation, unsupported action denied. |
| `ResourceFacts.owner_account_id`, `recorded_student_id`, `style_id`, `instructor_assigned` | Trusted current facts supplied by the owning component, not request JSON; absent/invalid denies where required. Style ID format resolved by R003. |
| `PermissionDecision.allowed` | Boolean determined by full allow conditions; denial default. No data disclosure on denied context. |

See [authorization contract](contracts/authorization.md). Future stored style/role relationship and referential integrity belongs to R003. Preserve stable account UUIDs across R002 credential lifecycle and replacement. The fixture for unrelated accounts/styles supplies facts to isolated test code only and cannot provision extra ordinary accounts or expose a test endpoint.

## Security event and host monitor state

| Field | Type / rule |
| --- | --- |
| `timestamp` | UTC ISO-8601 |
| `severity` | allowlisted info/warning/error |
| `event_code` | fixed enum from application or operator wrapper |
| `operation`, `outcome`, `target_attribution` | allowlisted meaningful action/result/safe target category |
| `actor_attribution` | `local_operator`, `authenticated_student`, `authenticated_instructor`, `unverified`, `local_monitor` as appropriate |
| `account_id` | optional validated UUID for verified identity only; omit when unknown or from untrusted inputs |
| `target_role` | optional trusted role slot for operator lifecycle events, no credential/username payload |
| Host monitor `journal_cursor`, `last_success_at`, bounded `alert` record | Operator-owned mode-restricted state outside app mounts. Bounded fixed schema/allowlist, no arbitrary message bodies or credentials. Detect stale run, known suppression/loss, threshold/event and alert status. |

The actual host journal already records Docker tag and UTC intake. Never log password, verifier, key, raw cookie/CSRF, submitted username or arbitrary request content. Operator-command audit record comes from guarded host wrapper on trusted operation result. Security events and derived alerts are restricted operator-only and remain available when app stopped. Review existing rate/retention and detection rules in [security verification](security-verification.md).
