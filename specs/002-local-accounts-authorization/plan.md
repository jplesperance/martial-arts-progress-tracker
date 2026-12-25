# Implementation Plan: R002 — Local accounts and authorization foundation

**Branch:** `feature/002-local-accounts-authorization` | **Date:** 2026-12-24 UTC | **Spec:** [spec.md](spec.md)

**Input:** G01-approved [R002 specification](spec.md), SHA-256 `a77b5b3f475b2ba78209d7943013a266b7ad1de9405610dc5c4e376e1d336098`. Base `5c17fcbb753c435015ae419074b9fe6d193bbfc6`, actual integrated R001. [Validation V008](validation.md) records explicit maintainer G01 approval.

**Status:** G02 design approved 2026-12-24 UTC. See the [approval and IMPLEMENT readiness evidence](validation.md#final-g02-and-implement-readiness). Execution requires a separately scoped implementation instruction.

## Summary

Extend the existing local R001 foundation with exactly two durable accounts (one student, one instructor), server-local operator administration, password verification and ephemeral authenticated sessions. Preserve offline HTTPS, protected storage and the existing read-only status interface. Add explicit same-origin authentication operations and a deny-by-default backend role/ownership/style permission contract. Use existing standard-library cryptography and protected local journal with a limited host-side detector to avoid new services and native dependency builds. Account data is authenticated with a separate integrity key. Review remaining storage/incident/MFA risk-based target gaps explicitly before implementation. See [research.md](research.md), [proposed ADR-019](../../docs/adr/019-r002-local-account-and-session-security.md), [data model](data-model.md), [security verification](security-verification.md) and [contracts](contracts/operations.md).

## Technical Context

| Item | Proposed baseline |
| --- | --- |
| Language/version | Existing CPython 3.13.18 and TypeScript 6.0.3, Node 26.15.1 and pnpm 12.30.1. Verify current approved pins in `deploy/toolchain.lock.json`, project manifests and locks. |
| Primary dependencies | Existing FastAPI 0.168.3, Pydantic 2.14.4, SQLAlchemy 2.0.59, Alembic 1.20.1, Uvicorn 0.58.0 and React 19.3.1. Standard-library `hashlib.scrypt`, `hmac`, `secrets`, `sqlite3`, bounded clocks and filesystem locking. New Python/npm dependencies are not proposed. Offline common-password lookup data requires exact source/license/digest review before use. |
| Storage | Existing protected LUKS2 durable SQLite with DELETE journaling, `synchronous=FULL`, bounded busy timeout and explicit migrations. Proposed `0002_local_accounts` authenticated singleton manifest and separate operator-managed integrity key. Sessions and throttle are in memory. No persistence of session credentials or new domain/style resources. |
| Testing | Existing pytest/coverage, strict mypy, Ruff, Bandit, Vitest, Selenium/Firefox, contract export/validator, ShellCheck, Gitleaks, Trivy, pip-audit, pnpm inventory/signatures; current approved locked versions. Add focused unit, API/SQLite/CLI integration, security, contract and packaged tests. |
| Target | Same authorized isolated Ubuntu 26.04.1 LTS amd64 guest (2 vCPU, 4 GiB, dedicated disposable encrypted storage), Docker 29.10.2/Compose 5.8.1 as tested R001 reference, approved Docker minimum 28, Alpine 3.25.1 musl runtime/proxy, trusted dual-family LAN, HTTPS HTTP/1.1 Caddy proxy and private mTLS application service. See ADR-007/010/012/015 and actual R001 evidence. R001 environment names remain compatible. |
| Project type | Existing single Python web application, bundled React shell, guarded Compose and host operator commands. One Uvicorn worker, no identity service, cloud logging, additional public endpoints or administration UI. |
| Performance goals | Preserve the existing ready-shell <=5s effective Firefox constraint. R002 ordinary sign-in p95 <=2s on ready isolated Firefox. Use 20 serial trials, five per role and WAN-condition combination, timed from submission to correct identity/role rendering. Require all 20 successes and use nearest-rank p95 (19th sorted value). The [quickstart](quickstart.md) defines the procedure. One expensive KDF at a time across application/operator; within existing 1 CPU/256 MiB app and bounded FDs/PIDs/concurrency, no OOM. Measure exact image/host timings and resource peak. Keep throttle recoverable within configured 60-second cooldown. Host security alert visible within six minutes of detectable condition on healthy host. |
| Constraints | Approved two-account limit, server-local commands, 2h idle/24h max, fresh sign-in on restart, offline operation, no ordinary user admin, no secrets/raw payload logs or persistent bearer secrets, no cross-origin writes. Existing protected volume and physical host controls preserved. |
| Scale/scope | Exactly one student slot and one instructor slot once provisioned. Up to 16 concurrent sessions per account, one application process. Synthetic unrelated permission facts only in test. Later feature data and actual protected business operations remain in their roadmap scopes. |

Research resolved design options in D01–D06. Exact corpus artifact, target crypto/mem/latency, authenticated state/recovery and alert controls must receive their planned evidence. The current authoring synthetic scrypt/HMAC feasibility check is documented in D01. No application runtime or isolated candidate test has occurred for R002.

## Constitution Check

**Pre-Phase 0:** G01 approval and approved spec content hash V008 verified, R001 actual integrated dependency and clean base confirmed, active feature pointer and branch match. P01 scope/requirements, P02 trust boundaries, P03 minimal extension of existing components, and P07/P08 constraints reviewed before research. Planning entry PASS. No known constitutional violation is authorized. G02 controls are proposals and must be reviewed after design, task generation and analysis.

| Principle | Applicability / design work | Verification and gate |
| --- | --- | --- |
| P01 Specification-driven | All 14 FR and six SC; authorized local two-account scope, four maintainer clarifications, explicit dependencies. | Requirements traceability below, future tasks and tests by SC/FR. G01 PASS, G02 final review. |
| P02 Security/privacy | Authentication, server authorization, password/session/key lifecycle, interaction/ingress and protected storage/logging, threat/ASVS delta review. | [Security verification](security-verification.md), negative API/CLI/real packaged tests and independent code/security review. G02–G04. |
| P03 Architecture | Extend existing service, standard library and host controls with no new server or package; record material choices in ADR-019. | ADR/design review G02, modular and minimal source review G03/G04. |
| P04 Tests | Test-first behavioral tests, controlled failing test before implementation, success/negative/boundary/recovery, no required skip. | Unit/integration/contract/security/packaged browser evidence; coverage thresholds below. G03/G04/G05 as applicable. |
| P05 Maintainability | Typed Python, documented bounds, strict lint/type checks, readable compatible React state. | Existing Ruff/mypy/frontend quality checks and code review. |
| P06 Contract | Same-change implementation, contracts and verification. Existing status contract retained; explicit new auth API and CLI contract; reusable authorization semantics. | Full current OpenAPI export comparison, baseline status operation equivalence, boundary tests. |
| P07 Supply chain | No new runtime package proposed. Review exact current locked graphs, source/digest/license password corpus, installed native crypto and fresh advisories, verified pins and inventory. | G03 candidate audit, G04 fresh scope per approved policy, G05 fresh all graphs only for actual release. No inherited risk approval. |
| P08 Data | Preserve foundation store, authenticated complete two-slot state, explicit migration/repair, protected key recovery, transaction and race tests. | Migration/restore review and actual disposable tests, including recovery interrupted before and after publication of the authenticated pending-role state and [separate key restoration and denial](contracts/operations.md#account-integrity-key-recovery); ASVS V11.3.3 decision before G02. |
| P09 Operations | Protected local events, bounded retention/loss, independent host monitor and escalation, no secret logging. | Event/denial/capture/flood and six-minute alert tests, V16.4.3 decision before G02. |
| P10 Resource efficiency | User-selected session times, no uncontrolled in-memory registry or KDF concurrency, existing image resources and measured sign-in. | Actual packaged measurement and bounded abuse/recovery. |
| P11 Git | Dedicated branch actual integrated base, no concurrent shared migration or lock changes without coordination, reviewed protected PR. | Inspect branch/worktrees, exact candidate and required statuses, postmerge check G04. |
| P12 Docs | Same-change contract, operator instructions, architecture/security delta, feature validation and handoff. | Docs drift review at each relevant change and G03/G04. |
| P13 AI governance | Human-approved decisions, current evidence and independent reviews; AI engineering assistance only. Production AI controls non-applicable (no AI system). | Actual G01/G02/G03/G04 approvals and scoped reviews. |
| P14 Build/release | Existing pinned images and immutable artifact, audit and review binding; exact packaged candidate. | Actual CI workflow and protected verification success, fresh applicable audits and G05 release evidence when authorized. |
| P15 Improvement | Investigate failures at their cause, preserve raw evidence and add regression checks for corrected defects. | Gate records and reviewed remediation. |

**Post-Phase 1:** proposed D01–D06, data, API, operator and security controls address the defined scope. The design avoids additional identity infrastructure and new native crypto build dependencies. The approved R001-only storage/logging dispositions must be reassessed for R002 and V6.3.3 single-factor scope reviewed. Remaining permitted residual risks require explicit maintainer dispositions, control policy/source approval and reviewed plan/tasks/analysis before G02 PASS. Unknown or unresolved mandatory evidence blocks affected implementation. No constitutional exception is presumed. Task generation and cross-artifact analysis remediation are recorded in validation. The [final G02 decision](validation.md#final-g02-and-implement-readiness) approves the revised artifact set and applicable controls. See [validation](validation.md).

| Gate | Current disposition |
| --- | --- |
| G01 | PASS — explicit maintainer V008 approval, exact reviewed content. |
| G02 | PASS — explicit maintainer approval and [IMPLEMENT readiness](validation.md#final-g02-and-implement-readiness). |
| G03 | NOT RUN — no R002 implementation candidate. |
| G04 | NOT RUN — requires actual proposed merge and protected verification. |
| G05 | NOT RUN — full-product or separate explicitly authorized release event. |

## Project Structure

### Documentation (this feature)

```text
specs/002-local-accounts-authorization/
├── spec.md                 # G01-approved requirements
├── plan.md                 # proposed Phase 0/1 design
├── research.md             # decisions and evidence
├── data-model.md           # canonical fields and transitions
├── security-verification.md # scoped threat/design and verification review
├── contracts/
│   ├── openapi.yaml        # complete current API contract incl. existing R001 status
│   ├── operations.md       # guarded operator, session, UI and policy semantics
│   └── authorization.md    # reusable permission facts/matrix
├── quickstart.md           # proposed actual validation procedure
├── validation.md           # gate and review evidence
└── tasks.md                # later $speckit-tasks output
```

### Source Code (repository root)

```text
src/martial_arts_tracker/
├── app.py                  # existing app + explicit auth routes
├── security.py             # exact per-route HTTP/CSRF/body and response boundary
├── config.py               # guarded account integrity-key location
├── db.py                   # schema, lock and migration/restore lifecycle
├── diagnostics.py          # safe event schema
├── __main__.py             # explicit local operator entry point and service startup
├── accounts.py             # proposed authenticated manifest, password policy and mutation
├── sessions.py             # proposed opaque bounded sessions and abuse controls
└── authorization.py        # proposed trusted principal/policy decision
migrations/versions/
├── 0001_foundation.py      # preserve historical revision
└── 0002_local_accounts.py  # proposed upgrade
frontend/src/
├── App.tsx                 # signed-in/signed-out UX, preserve existing status
├── status.ts               # existing public readiness contract
├── auth.ts                 # proposed typed same-origin session client
└── styles.css              # role clarity and accessible status/errors
deploy/
├── guarded-compose         # existing guarded local operator extension
├── Caddyfile               # preserve trust controls; extend exact auth errors
└── proposed local host event reviewer/timer and key setup guidance
compose.yaml / Dockerfile   # only required protected key/data and packaging changes
scripts/                    # existing contract/candidate/coverage/audit tooling
.github/workflows/          # existing protected CI, active full R002 contract/scope
/tests/unit, integration, contract, security, e2e
```

**Structure decision:** Use the existing app process, SQLite storage and packaging. Keep account/session/authorization responsibilities explicit and small. New module names above reserve proposed ownership, not existing files. No new service, database, role administration browser endpoint, framework, runtime package, or production test fixture. Coordinate shared migrations, coverage checker, CI workflow/contract selection and roadmap with R001 documentation closeout before merging.

## Phase 0 decisions and Phase 1 design

[Research D01–D06](research.md) records the selected alternatives, source evidence and constraints. [Data model](data-model.md) defines exact proposed logical fields, authenticated representation and invariant-preserving operations. [API](contracts/openapi.yaml), [operator/browser](contracts/operations.md) and [authorization](contracts/authorization.md) contracts are the verification input. Update each corresponding implementation and contract in one change. [Quickstart](quickstart.md) provides the future authorized disposable validation sequence. The design's threat and ASVS review is [security-verification.md](security-verification.md). [ADR-019](../../docs/adr/019-r002-local-account-and-session-security.md) requires approval at G02.

### Python Engineering Standards Check

Engineering standards v0.1.0 are proposed project-wide. The existing approved R001 applicable profile remains binding for unchanged shared behavior. The maintainer approved the R002 profile below at G02, including its exact thresholds and scope.

| Control | Applicability and verification |
| --- | --- |
| PY-01 | Existing maintained Python/platform pins, exact musl/glibc crypto capability and support review. Pinned source verification, no silent upgrade. |
| PY-02 | Existing `src`, tests, migrations, spec/context/ADR, no secret or raw audit data in Git. |
| PY-03 | Locked `uv`, pnpm and existing build inputs, verify resolved graph and approved offline common-password artifact. No new package without review. |
| PY-04 | Existing Ruff security lint/format, strict mypy of src/migrations/scripts, frontend lint/typecheck and clear module ownership. |
| PY-05 | Test-first; 100% required test pass, 80% combined statement/branch Python coverage over existing owned src/migrations/scripts scope and 90% for **each existing** critical module in `scripts/check_coverage.py` plus `src/martial_arts_tracker/accounts.py`, `sessions.py`, `authorization.py`, `migrations/versions/0002_local_accounts.py` and any introduced security-critical Python host monitor/key utility. Existing critical inventory preserved. Frontend 80% each statements, branches, functions and lines (existing threshold). All applicable real security scenarios required. |
| PY-06 | Verified server-side credential/authorization, HMAC key and state, session/CSRF, safe input/error, egress/mTLS and operator-only security boundaries. V11.3.3/V16.4.3 reassessment and V6.3.3 scope decision. |
| PY-07 | Existing Bandit, Ruff, Gitleaks, Trivy config/images/modules, pip-audit, pnpm registry signatures/inventories, source and native provenance. Independent security/dependency review, actual packaged DAST and current finding-specific disposition. Verify current native dependencies including OpenSSL and live hosted kernel follow-up. |
| PY-08 | Complete OpenAPI and operator/policy contracts; exact revision, bounded SQLite mutation, tested migration/source/target/failed recovery, preserve both durable identities and session invalidation. |
| PY-09 | Existing health, resource and event controls with fixed safe security events, bounded host reviewer and operator escalation. Benchmark actual target, two-hour/24h expiry and abuse recovery. |
| PY-10 | N/A for runtime AI; feature has no model/agent integration. |
| PY-11 | Dedicated branch and exact base, reviewed PR, no unauthorized commits/pushes/merge/deploy, separate gate decisions. |
| PY-12 | Existing exact source/build/stage/archive/lock/SBOM evidence and eight hosted jobs. Preserve established branch protection and immutable run/attempt binding; add required R002 manual review scopes and active full contract. |
| PY-13 | Same-change docs/contract/security verification updates, validation, protected handoff, root-cause review and tracked residual risks. |

### Ordered delivery and evidence

| Delivery group | Traceability | Proposed change and acceptance boundary |
| --- | --- | --- |
| A. Approved design and controlled data/bootstrap | FR-003/004/012/013/014, SC-002/006 | G02 controls, ASVS reviews and risk owner decisions, verify native support and offline password corpus provenance/license/hash/count, protected independent key provisioning/recovery and restricted host logging design; no bypass. |
| B. Protected account store and operator lifecycle | FR-001/003/007/011/012, SC-001–003/005/006 | Test-first schema, exact singleton and HMAC, key mismatch/removal/tamper fail-closed, staged migration and verified forward recovery, bounded concurrent transactions/locks, guarded TTY operator commands, first/second slot creation and third/duplicate/role denial, reset/disable/reactivate without unrelated-session disruption; safe host audit. |
| C. Local sign-in and session lifecycle | FR-002–007/010/011/012/013, SC-001–003/005/006 | Test-first KDF/password/rate limits, in-memory registry, exact expiry, current account revision and session invalidation, exact host/Origin/CSRF and body dispatch, no-store cookie/error contract, password update/partial/retry races, frontend sign-in/out/change role and offline state. |
| D. Reusable permission boundary | FR-008/009/010/014, SC-001/004 | Test-first central trusted action/owner/style fact matrix, denied direct/forged/unknown/unsupported actions and stale sessions, controlled synthetic fixtures only, role display and explicit auth contract. |
| E. Operational/security completeness and candidate review | FR-011–014, all SC | Host journald detector and alerts, packaged trusted and untrusted ingress, offline and migration/recovery, exact candidate/complete graph audit, security/contract/migration/code/dependency/documentation review, coverage and immutable evidence, G03. Separate actual G04 and future authorized G05. |

A and B are prerequisite to normal login/session work. C and D share trust and current account interfaces and must agree their contracts before integration. Frontend UI tests and isolated operator scripts can proceed in independent components after their API/CLI contracts and fixtures are fixed. Do not run unresolved G02-dependent implementation tasks. Preserve `0001_foundation` and R001 archived validation; update R002 current contract, coverage and validation scope with code in the same change. Later task generation derives individual tasks, dependencies and files from this table.

### Verification and gate plan

Use [quickstart](quickstart.md) and [security verification](security-verification.md). Capture exact candidate source, installed platform/build graph and stage/OCI/archive/lock digests, trusted artifact and test scope, report/hash, actual UTC/exit/outcome and independent review. Negative candidate checks reject missing/stale/incomplete/mismatched evidence and unsupported findings. R001 required eight-job workflow and environment protection remain in force. Update the hardcoded R001 full contract/coverage/manual review scopes to require current R002 delta plus applicable R001 regression and preserve exact frozen historical evidence. Do not infer active feature from an untrusted PR or ignored workspace pointer. Make explicit version-controlled current feature/contract selection in trusted workflow and validate it at verification. Review actual G04 operations and source-specific graph audits under existing approved policy. G05 refreshes all actual resolved graphs for a separately authorized release. No automatic new release or deployment.

## Complexity Tracking

No unapproved constitutional deviation is assumed. The separate account-integrity key, authenticated singleton and host-local reviewer are proposed controls to address the changed security boundary while minimizing added dependencies and infrastructure. The four ASVS target gaps have scoped dispositions in the final G02 record.
