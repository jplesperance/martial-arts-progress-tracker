# Quickstart and verification guide — R002

**Status:** Proposed Phase 1 validation/run guide. This specification is G01-approved. G02 approval is recorded in validation V013. Actual R002 packaged candidate and host acceptance remain pending. Commands marked **proposed** are the interface names to be implemented and verified in R002. The existing [R001 quickstart](../001-secure-application-foundation/quickstart.md) and [CI configuration](../../deploy/ci-configuration.md) supply the unchanged bootstrap, isolated network, storage, tool and evidence instructions.

## 1. Entry and environment

Obtain final explicit G02 approval after reviewed plan/tasks/analysis, scope decisions, ASVS and risk dispositions, approved credential policy/corpus and protected key/monitor procedure. Verify active feature/branch/worktree, actual approved R001 integration, reviewed source/lock changes and current applicable toolchain and provider advisory data. Use the already authorized isolated Ubuntu 26.04.1 amd64 test VM, dedicated disposable LUKS2 storage and synthetic accounts, never the ordinary application or host services. Retain existing trusted IPv4/IPv6 client, denied guest/untrusted clients, uplink simulator, local CA and approved Firefox/geckodriver. Do not install browser updates or depend on WAN during runtime acceptance. Verify the R001 hosted-kernel remediation follow-up at applicable next integration/release and the expiry, and current native toolkit/crypto version evidence. Existing scoped approvals must be explicitly re-evaluated if applicable to the R002 candidate.

Use candidate-specific restricted external evidence directory and actual pinned bootstrap. `R002_EVIDENCE_DIR`, `R002_AUDIT_DIR`, `R002_REVIEW_DIR` and `R002_CANDIDATE_DIR` are operator-selected protected absolute paths outside checkout; record their stable evidence locator and exact revision. The approved `R001_CI_PYTHON` is supplied by the existing bootstrap. Actual command results, timestamps, hashes, exit status and limitations are recorded in [validation.md](validation.md). Do not copy raw secrets or credentials into evidence or repository.

## 2. Authoring quality and protected scope tests

After implementing each behavior test-first, run the following existing commands with the approved pinned environment. New security tests and coverage inventory extensions are proposed implementation work.

```bash
uv lock --check
uv sync --locked --no-default-groups --group dev --no-build --python "$R001_CI_PYTHON" --no-python-downloads
uv run --no-sync ruff format --check .
uv run --no-sync ruff check .
uv run --no-sync mypy src migrations scripts
uv run --no-sync pytest -m 'not e2e' --junitxml="$R002_EVIDENCE_DIR/python-tests.xml" --cov=src/martial_arts_tracker --cov=migrations --cov=scripts --cov-branch --cov-report=json --cov-fail-under=80
pnpm --dir frontend install --frozen-lockfile --ignore-scripts
pnpm --dir frontend run lint
pnpm --dir frontend run typecheck
pnpm --dir frontend run test:coverage --reporter=json --outputFile "$R002_EVIDENCE_DIR/frontend-tests.json"
pnpm --dir frontend run build
uv run --no-sync python scripts/check_coverage.py --pytest-report "$R002_EVIDENCE_DIR/python-tests.xml" --frontend-test-report "$R002_EVIDENCE_DIR/frontend-tests.json" --report coverage.json --source src/martial_arts_tracker --source migrations --source scripts --overall 80 --critical 90
PYTHONPATH=src uv run --no-sync python scripts/export_openapi.py --output "$R002_EVIDENCE_DIR/generated-openapi.json"
uv run --no-sync python scripts/verify_contract.py --expected specs/002-local-accounts-authorization/contracts/openapi.yaml --actual "$R002_EVIDENCE_DIR/generated-openapi.json"
```

The contract target is already authored but the current app has only the R001 status route. The full R002 contract comparison is expected to fail before implementation. Extend tests to use explicit current full R002 contract and verify preserved exact R001 status baseline. Preserve the existing critical Python file inventory plus all new auth/session/permission/crypto/migration/host security code listed in plan. Require >=90% combined per critical file/module and >=80% package-wide, all frontend dimensions >=80%, no required skipped/xfail/zero-collected checks, lint/type pass. Validate actual scoped security and regression behavior, not coverage alone.

- Unit tests: credential length/composition/UTF-8/context/common list and exact scrypt parameters, HMAC verification-before-parse, canonical two-slot state, expiry clocks and rate boundaries, default-deny permission truth table, safe event schema.
- Integration tests: explicit initialization/upgrade from actual R001 prior schema, role slots and duplicate/third/disabled-slot denial, atomic password changes/rollback, concurrent reset/change/login/revision and maintenance locks, active unrelated account sessions, recovery pending and compatible restoration, bounded CLI arguments/TTY and no secret output.
- Contract/security tests: exact current API success/error/body/schema/headers/cookies, login wrong/unknown/disabled and origin/header/CSRF rejection, current-session logout and affected account invalidation, direct permission/admin/role spoof/unknown action, missing or corrupt key/manifest, no CORS or production fixture operations, legacy R001 status/parser/transport. Use synthetic state only.
- Existing static scans (Ruff security rules, Bandit, Gitleaks and Trivy configuration) and candidate audit/coverage scripts require actual result and finding-specific review. Review new/changed Bandit fixed-argv subprocess contexts, exact scanner findings and independent source code security/dependency/contract/migration review. No blanket prior dispositions.

## 3. Isolated installation and local administration (proposed operator extensions)

Prepare protected test profile with exact candidate application/proxy IDs and new `R002_ACCOUNT_KEY_FILE` path outside disposable application data, following [operator contract](contracts/operations.md). Use host operator identity and existing guarded compose with protected environment file `R001_ENV_FILE`; no secret values in shell arguments. A key setup command is proposed; only on a new authorized isolated configuration, it creates the configured file once with exact ownership/permissions. Preserve the key securely and separately. For existing state use the [stopped-service key recovery procedure](contracts/operations.md#account-integrity-key-recovery).

```bash
# Proposed R002 command; never run against an ordinary instance.
deploy/guarded-compose --env-file "$R001_ENV_FILE" --project-name r001-r002 account-key-init
# Select either init for an empty synthetic store or migrate for the existing exact R001 fixture.
deploy/guarded-compose --env-file "$R001_ENV_FILE" --project-name r001-r002 init
# For the distinct prior-version fixture, use migrate instead of init.
# deploy/guarded-compose --env-file "$R001_ENV_FILE" --project-name r001-r002 migrate
deploy/guarded-compose --env-file "$R001_ENV_FILE" --project-name r001-r002 start
# Before provisioning a fresh test store, disable WAN access and confirm trusted LAN access from both test clients.
# Keep WAN disabled through both clients' sign-ins in step 4.
# Enter synthetic passwords only at the protected hidden terminal prompt.
deploy/guarded-compose --env-file "$R001_ENV_FILE" --project-name r001-r002 account create student student-r002
deploy/guarded-compose --env-file "$R001_ENV_FILE" --project-name r001-r002 account create instructor instructor-r002
```

Verify exactly two slots, one each, no default account, no password/token or key in output, actual journal records for both operations and read-only key binding app-only. Attempt duplicate username, occupied role, third account, invalid role/args and insufficient operator privileges. Confirm accounts stable and denied attempts unchanged. Verify setup without key, wrong key, missing or changed account state, incompatible migration, wrong installation and failure-safe recovery on individual disposable copies. On the disposable fixture verify successful restoration from the trusted same-key copy and revalidation before startup. Verify blocked recovery and unchanged store for wrong or untrusted key material, suspected compromise and absence of a trusted key and state pair. Verify pre-migration recovery copy and staged/atomic publication; never lose or replace the ordinary store.

With valid active sessions for both roles, run proposed `account reset-password student`, `account disable student`, `account enable student` via same guarded prefix. Verify changed/deactivated account old sessions fail and instructor's valid session remains operational with no service restart. Test password-change through browser, reset recovery, simultaneous mutations and role-preserving restore reconciliation on authorized fixture. On a disposable compatible R002 recovery fixture, stop the service and invoke guarded `migrate --recover NAME`. Exercise interruption immediately before publication and verify the original store remains unchanged. Exercise interruption immediately after publication and verify the authenticated recovered state already refuses normal startup. Use `account reconcile ROLE <active-or-disabled>` with fresh credentials and confirm startup stays blocked until every pending role is reconciled. No actual external backup or ordinary database operation is authorized in R002 acceptance.

## 4. Packaged local browser, security and availability (FR-001–014, SC-001–006)

Use exact loaded candidate and environment values documented in R001 quickstart (`R001_TEST_URL`, `R001_EXPECTED_BUILD_VERSION`, `R001_TEST_CA`, `R001_FIREFOX_BINARY`, `R001_GECKODRIVER`, `R001_FIREFOX_PROFILE`, and applicable disposable storage fixture configuration). After implementing R002 suites, the existing packaged suite command will include all planned e2e browser, host ingestion and security cases:

```bash
uv run --no-sync pytest -s tests/e2e tests/security -m e2e
```

Run on authorized test host/network with exact runtime/proxy layer identity, browser CA, no downloads and isolated synthetic state.

For the packaged Firefox sign-in trials, configure `R002_CONFIRM_SYNTHETIC=yes`,
`R002_TEST_ROLE` for the authorized client, `R002_TEST_WAN` for the verified
network condition, and `R002_TEST_CREDENTIAL_FILE` as the absolute path of an
operator-created mode-0600 file with the disposable account's username and
password. Keep that file outside the checkout, builds and evidence. Run the
trials across both roles and WAN conditions, using the two established trusted
clients for SC-001. Retain timings and results with the exact loaded candidate
identity. Test every applicable R001 regression and all [R002 security controls](security-verification.md).

| Scenario | Expected evidence |
| --- | --- |
| Local login and offline | Record WAN denial and trusted LAN reachability from two distinct test clients before provisioning. With WAN still denied, provision both accounts and verify 2/2 successful sign-ins across the two clients with correct role and identity. Check invalid/unknown/disabled generic responses. Preserve ready-shell <=5s and verify sign-in latency with the procedure below. |
| Session and user activity | Secure cookie flags, token/CSRF separation, no client storage; exact 2h idle and 24h absolute boundary using controlled time in isolated integration tests, actual real browser positive/negative and background-no-refresh. Logout/current-password and operator resets/disable invalidate exactly affected prior sessions; restart and replacement require fresh login for both. |
| Authorization and CSRF | Invalid session, role spoof, another identity, unknown/missing facts, direct invocation, unrelated origin legitimate/forged request denial. Auth route exact method/size/header/content contracts; Caddy pre-router bounds and existing dual-stack negatives. Actual role context restored only by verified new login. Synthetic future-style policy tests have no ordinary endpoint/data. |
| Protected state/recovery | Account persistence through replacement, prior schema migration, malformed/corrupt/deleted manifest and altered MAC/role/credentials/wrong key/install denial, existing LUKS removed-disk/locked/unlock/reboot checks. Simulated known recovery invalidates sessions and reconciles current accounts. Old genuine-state replay limitation remains recorded. |
| Resource limits and abuse | Single KDF active across app/account operations under existing cgroup (1 CPU/256 MiB) and fixed failure window; fifth invalid attempt in 60s triggers finite cooldown; blocked attempts cannot extend it; successful recovery, no account leak, no unbounded registry. Cap 16 current sessions per account, correct behavior on capacity. |
| Security events and host reviewer | Retrieve all required sanitized actual login, deny, operator credential/activation, session and integrity events; verify protected host-only read/modify boundary and the live operator-command event capture. Verify the R001 journal settings and each D05 event flag, observed suppression/loss, and stale status when the last successful run is missing or older than six minutes. Confirm operator-only alert availability within six minutes on a healthy host, postfailure retrieval and escalation. No secret data in inspected logs. |

For sign-in latency, use Firefox on the ready isolated guest. Run 20 serial sign-ins, five for each combination of student/instructor and WAN enabled/disabled. Begin each trial signed out on the ready form; measure elapsed time from submit to rendering the correct signed-in identity and role. Record all observations and network conditions. Require 20 successful sign-ins, with the 19th value in ascending order (nearest-rank p95) at or below two seconds. Record peak resources and confirm no OOM under the approved limits. Run the existing five-second ready-shell check separately.

On the stopped disposable R002 fixture, remove its installed test key and use the guarded `account-key-restore /absolute/trusted/key-copy` operation with the fixture's same-key copy. Check that wrong or improperly protected copies leave the fixture unchanged and stopped. Verify correct restoration, unchanged database bytes and startup with fresh sign-in. Use synthetic keys and follow the [key recovery contract](contracts/operations.md#account-integrity-key-recovery).

Report each acceptance scenario, test scope and observed result. Use controlled dummy credentials and no raw protected log or session value in review. Stop app/proxy, remove only synthetic fixture stores/keys as approved, restore isolated network controls, lock disposable storage and preserve the ordinary host data and evidence. No actual production migration, unlock, deployment or publication is inferred.

## 5. Exact candidate audit/review and gates

Existing approved `scripts.build_candidate` builds pinned app/proxy and each dependency/base/stage graph from identified clean source. Use distinct external protected directories, actual current pins and supply-chain checks. G03 uses exact candidate and fresh audit with reviewed scope. Existing commands below run after committed/authorized candidate freeze, tool bootstrap and implementation of R002 scope additions. Record actual source, stage/base/OCI/archive/lock, installed feature/target/graph inventory and report hashes. No fabricated clean tree or skipped scopes.

```bash
uv run --no-sync python -m scripts.build_candidate --evidence-dir "$R002_CANDIDATE_DIR"
uv run --no-sync python -m scripts.verify_candidate audit --candidate "$R002_CANDIDATE_DIR/candidate.json" --audit-dir "$R002_AUDIT_DIR" --gate G03
uv run --no-sync python -m scripts.verify_candidate aggregate --candidate "$R002_CANDIDATE_DIR/candidate.json" --audit-dir "$R002_AUDIT_DIR" --review-dir "$R002_REVIEW_DIR" --gate G03
```

Preserve required R001 manual scopes (`isolated-host`, `firefox`, `protected-storage`, `operator-recovery`, `journal`, `vendor-tool-advisories`, `provenance-review`, `contract-review`, `security-review`, `dependency-review`). Require explicit R002 `auth-lifecycle`, `authorization-policy`, `account-storage` and `security-events` reviewed scopes or equivalent explicit mandatory R002 evidence judged and enforced at aggregate. Extend exact active full-contract verification and scope selection in trusted version-controlled workflow; no unchecked dynamic path or bypass. Follow all source-specific freshness, lock/stage/SBOM and scanner requirements inherited from the existing workflow. Record exact password corpus artifact and current native SSL/KDF capability. G03 is actual completion, not integration. G04 requires exact current proposed merge source, applicable fresh dependency audits and full required CI/prerequisites including binding, protected maintainer review and aggregate. Keep raw reports restricted and encrypted using existing transport; immutable per gate run/attempt locator before protected approval. Historical candidate hash/evidence cannot establish current gate without allowed identity and freshness. G05 remains fresh all resolved graphs and applicable full-release acceptance when separately authorized. Test aggregate negative paths including missing R002 auth evidence, wrong candidate/run/attempt, stale audit and missing disposition.

Use the existing actual branch protection and required CI checks. Reconcile documentation and scope after actual approved integration. R003/G05 release readiness remains separate. Record any remaining applicable investigations or blocked checks accurately.
