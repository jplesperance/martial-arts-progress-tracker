# Implementation Plan — R001 Secure application foundation

**Branch**: `feature/001-secure-application-foundation` | **Date**: 2026-12-16 | **Spec**: [spec.md](spec.md) (Approved)

**Input**: `specs/001-secure-application-foundation/spec.md` at `ab9b6cd7384cee26bba4fc76c24ad3f80fdeb6b3`, including eight maintainer-confirmed clarifications at that revision and the subsequent approved dual-stack clarification on 2026-12-17. **Plan status**: Approved R001 design and feature-specific engineering controls on 2026-12-18 after task generation and analysis. G02 and IMPLEMENT entry recorded in validation.md; G03 implementation verification passed on the exact candidate recorded in V079–V083; G04/G05 remain pending.

## Summary

Implement the first deployable Black Tiger martial arts tracker foundation as a single application container bundling the React client and Python API, with Caddy as the HTTPS ingress companion, a persistent SQLite store on a protected host filesystem and repeatable engineering verification. One local user operating future separate accounts is the first-release workload. Establish an explicitly initialized empty instance, local access and offline restart (including manual unlock following server reboot), five-second fresh navigation to the ready shell, durable storage across container replacement, safe failures, documented HTTP/operator contracts and candidate-specific quality/security checks. R002 delivers local accounts and authorization workflows, R003 onward delivers domain features, R011 delivers USB backup/restore. R001 provides no protected domain operations, test HTTP endpoint, data import or promotion functionality. See [roadmap R001](../../docs/roadmap.md#r001--secure-application-foundation).

## Technical Context

| Area | Proposed design / verified constraint |
|---|---|
| Language/version | Existing `.python-version` is 3.13. Target CPython `>=3.13,<3.14`, supported patched release pinned to exact version/image digest. React/ReactDOM 19 matching patches, TypeScript, Vite 8, Node.js 26 LTS build/test only. Verify actual supported versions/lock compatibility and record IDs before candidate checks. |
| Primary dependencies | FastAPI, Uvicorn, Pydantic 2 where directly used, SQLAlchemy maintained 2.x, Alembic, React, TypeScript/Vite. Approved stable versions pinned through locks. Caddy maintained image pinned by digest. Python app is source-only (no application wheel). Enforce third-party wheel-only build unless separately reviewed/audited. Review necessity, maintenance, license, source and transitive/platform impact for all new dependencies. |
| Storage | Single SQLite file on encrypted host-backed local filesystem verified through LUKS2/mapper identity, operator manual offline unlock. App-only and proxy-only directories with separate identities. Initial Alembic head `0001_foundation`. No historic schema yet. Existing-only normal startup. Explicit no-clobber initialization and controlled migration/recovery. [Data model](data-model.md). |
| Testing | pytest, pytest-cov/coverage.py branch mode, Ruff, strict mypy, HTTP/contract/migration/negative tests, Vitest, ESLint, TypeScript, actual stable desktop Firefox via Selenium and pinned geckodriver. Bandit, ShellCheck, Gitleaks, pip-audit, pnpm audit, Trivy and reviewed supply-chain/contract/migration/secure design checks. Proposed commands in [quickstart](quickstart.md). |
| Target platform | Maintainer-approved isolated reference Ubuntu 26.04.1 LTS Linux amd64 ([ADR-007](../../docs/adr/007-r001-reference-profile-revision.md), approved 2026-12-21), maintained Docker Engine ≥28 and compatible Compose with required mount semantics, 2 logical CPUs and 4 GiB RAM. Verify actual target OS/architecture/Docker/firewall/network/storage before affected isolated deployment and acceptance tasks. Actual home-server profile must be checked before authorized deployment. The observed Parrot workstation is an authoring environment. No production access authorized. |
| Project type | Greenfield modular web application, one app image plus TLS ingress companion. Same-origin HTTP JSON `/api/v1` interface, operator CLI. |
| Performance goals | FR-001/SC-001: maximum 5 s from fresh navigation to visible empty state when ready, current stable desktop Firefox, 5 repetitions per online/offline condition, repeat after restart and test-host reboot/unlock. Report all samples and max (also p95 for observation). One worker, concurrency cap 32, SQLite busy time 2 s. Proposed resource limits CPU 1, RAM 256 MiB and PID 64 per service. Local startup ready within proposed 60 s after unlocked/initialized storage, failure within documented bound. Reassess later feature capacity based on real workload. |
| Constraints | Approved trusted LAN IPv4/IPv6 profile under FR-002, deny guest/untrusted/internet/direct backend and unapproved prefixes/interfaces on both families, local trusted HTTPS at tracker.home.arpa and private internal mTLS, no runtime internet dependency. Explicit mount/DB initialization, fail closed on missing/locked/wrong storage, non-root least privilege, no secrets in code/logs. Request/response and timeout limits in research D05. No domain data or privileged HTTP endpoints in R001. User-confirmed backup policy belongs to R011. |
| Scale/scope | One personal operator, two planned account contexts in R002, one server and DB. Empty state, one documented public read-only status API plus browser shell/asset routes. Three user stories, 13 FRs and six success criteria. No horizontal scaling or remote/public deployment in first release. |
| Build and CI | `pyproject.toml`, `uv.lock`, `frontend/package.json`, `frontend/pnpm-lock.yaml`, separate verified stage/tool inventories, pinned runtime/base image digests and immutable CI action SHAs. ADR-010 approves Alpine 3.25/musl Python and frontend-build container images while retaining the Ubuntu/glibc authoring/CI environment; validate each installed native package graph against the same full lock and verify registry signatures for both contexts. Apply the reviewed signed Alpine APK patch locks in each affected stage (ADR-011). ADR-012 adopts a locked Caddy v2.11.9 standard module source build on the pinned Alpine base with Go 1.27.5; independently audit the resolved Go graph, both proxy stages and all immutable upstream base images. ADR-013 locks the custom uv source/Rust/Cargo build and requires host and Python builder executable digest equality. ADR-014 replaces the Node and npm bootstrap with Node 26 LTS and native pnpm 12.30.1, preserving the frontend graph. ADR-016 locks the patched source builds of standalone Gitleaks and Trivy on Go 1.27.5, retaining full source and linked executable advisory scopes. GitHub Actions and the GitHub origin are configured. Verify actual required statuses and branch protection before G04; external changes require separate authorization. Candidate identity, manifest and evidence in validation. |

Exact dependency patch versions, bootstrap artifacts and image digests are selected and verified at setup before use or locked resolution. Publisher-reviewed candidate inputs are indexed in validation.md. [Research D01–D06](research.md) resolves the technical selections. G02 establishes the approved target, sources, constraints and verification methods. Actual environment facts and pin compatibility are evidence at T002–T004 and other affected setup, deployment and gate tasks.

## Constitution Check

### Pre-research gate (2026-12-16, historical record)

- G01 reviewed against approved constitution v1.0.0, specification label Approved at committed revision `ab9b6cd`, prior clarification confirmations, 16/16 reviewer quality items and approved R001 roadmap. Requirements, eight decisions, security/privacy implications, dependencies (none), acceptance and five-second target recorded. Selection of the active directory and branch verified. G01 specification readiness is satisfied for planning. No later gate approval inferred.
- P01–P15 apply as assessed below. Confirmed React/Python/SQLite/Docker, LAN-only profile and separate future accounts constrain research. No applicable mandatory violation identified that prohibits research. Existing ADR-001/002/005 Approved labels explicitly preserve confirmed decisions while deployment layout, privilege/session details and storage protection specifics require review. ADR-006 proposes R001 refinements. Applicable standards v0.1.0 are proposed. P13/project-specific standards permit controls in an approved feature plan before profile adoption. This plan proposes them without claiming their approval. G02 final decision must follow tasks and analysis.

### Constitutional traceability and post-design recheck

| Principle | Applicability / required work | Proposed evidence / gate |
|---|---|---|
| P01 Specification-driven | All FR-001–013 and SC-001–006 mapped below, R001 and APP IDs retained, no domain scope. | G01 recorded. G02 task mapping/analysis and approval. G03 validation. |
| P02 Security/privacy | TH-001/008/018/022–027, server-side denial of protected operations, trusted HTTPS, encrypted storage, no secrets, input guards, positive and negative tests. No authentication-omission exception invoked since no protected operations exist in R001. Implement proper auth in R002. | Focused threat/design review below. ASVS matrix. Host ingress, storage, abuse and log tests and security review G02/G04. |
| P03 Architecture | Single modular deployment plus ingress, separate responsibilities, bounded complexity. | ADR-001/002/005 and approved [ADR-006](../../docs/adr/006-r001-foundation-design.md), design review/approval before affected implementation. |
| P04 Testing | Test-first for each planned behavior-changing test (expected failing result before implementation). Artifact/runtime checks run at applicable gate. Unit, integration, contract, security, real Firefox, migration/recovery and controlled negative checks. | G03 task acceptance and actual logs, G04 full suites/coverage, G05 candidate verification. No empty, skipped or xfailed required suite counts as pass. |
| P05 Quality | Locked Ruff, strict mypy, frontend lint/type/test, readable minimal code and reviewed error paths. | G03/G04 actual zero required lint/type violations and passing tests/coverage. |
| P06 Interfaces | [Versioned OpenAPI](contracts/openapi.yaml), [browser HTTP](contracts/browser-http.md), [operator CLI](contracts/operations.md). Each endpoint task synchronizes its contract and verifies behavior in same change. | Per-endpoint task operation, test command, contract/source revision in validation. Final full drift/compatibility and security review G04. |
| P07 Supply chain | Justify all deps, pin locks/build tools/images, audit affected merge graphs fresh and all release graphs fresh. Scope runtime/dev/tool/build/transitive/platform/artifact. Incomplete or stale evidence blocks. | Candidate manifest/inventory, exact graph audit and review, G04/G05 separate evidence. [Quickstart](quickstart.md). |
| P08 Data lifecycle | Initial singleton/schema revision, explicit init, correct protected storage, fail-safe persistence, bounded transactions, reviewed migrations and recovery copy. | Test-only marker, constraint and migration checks, protected removed-disk and recovery tests SC-002/003. R011 owns USB recovery workflow. |
| P09 Reliability | Bounded startup/requests, local service health/readiness and sanitized logs, restart/recovery operator guidance. | Simulated failure, lock, mismatch, restart, limit and log review FR-013/SC-006. |
| P10 Efficiency | Five-second fresh navigation, bounded workload, resource caps and representative measurements. No unbounded query/retry/payload. | SC-001 exact environment/all trial times. Resource and failure tests. |
| P11 Change management | Dedicated active feature branch and source/evidence control, reviewed PR and protected base, no unauthorized commits/releases. | Base `ab9b6cd`, clean initial worktree, G04 PR and actual integration revision, retention policy to approve before first completion. |
| P12 Documentation | README/config, architecture, contracts, operator recovery, decisions and project context must be updated or verified in the same change for each affected behavior. T042 performs final drift review. | G03 documentation task acceptance, G04 documentation synchronization and closeout. |
| P13 AI governance | Scope-bound planning, observed vs proposed evidence, independent human approvals and no fabricated results. Codex-assisted feature review required before completion. | Plan and task/gate evidence, handoff and pre-integration review. Production AI system controls inapplicable: no AI features/runtime. |
| P14 Release integrity | Controlled build, pinned assets, final image and stage identity, provenance/SBOM, reproducible dependency state, fail-closed actual CI and candidate/release approval. | Two clean builds SC-004, source/artifact/lock digests, final artifact tests, current audit and authorized G04/G05. |
| P15 Root-cause analysis | Applicable engineering process, no significant failure observed in planning. Investigate actual repeat failures/incidents, capture corrective measures and regression tests. | G03–G05 issue/validation findings and RCA where triggered. |

### Gate decisions

| Gate | Planning disposition | Work/evidence required |
|---|---|---|
| G01 | PASS for entry to planning | Approved spec committed at input revision. Measurable criteria, security constraints, prior review and clarifications. |
| G02 | PASS — maintainer-approved R001 design and IMPLEMENT preflight | Approval reconciled in [validation.md](validation.md#final-g02-approval-and-implement-readiness). Approved reference target, design, ADR-006 and feature controls; task/requirement/field and contract traceability, threat/design review and renewed requirements-quality checklist completed. Both R001-only ASVS gap dispositions remain applicable with required compensating controls and R002 review. Before dependency resolution, T002/T003 verify supported bootstrap artifacts and provenance; T004 reconciles toolchain. Before isolated deployment, T024/T025 verify actual environment, host profile, protected storage/credentials, dual-stack ingress and journal controls; before G04 T039/T045 verify actual CI. Actual runtime checks remain mandatory. |
| G03 | NOT RUN | T002–T044 only, following T001 preflight. Each task accepted only with test-first evidence where applicable, required actual positive/negative checks, contracts/docs synchronized, evidence recorded. |
| G04 | NOT RUN | Exact actual merge candidate, all required CI statuses, fresh affected graph audits on dependency change (propose all each candidate), actual host/Firefox and storage/negative evidence, security, contract, migration, supply-chain/code/doc reviews, approved disposition and reviewed PR. No integration before approved gate. |
| G05 | NOT RUN | Every actual release candidate receives fresh audit of all applicable resolved graphs, artifact-specific identity, SBOM/security and integrated acceptance/recovery, approved release disposition. Authorization separate. |

Post-Phase 1 design constraints remain compatible with P01–P15 and approved R001. No constitutional exception requested or granted; the two approved scoped ASVS target gaps retain mandatory controls. The approved target and design satisfy G02 planning prerequisites. Actual provisioned environment, toolchain, runtime and candidate enforcement are verified by the specific implementation and integration tasks. No implementation or runtime result is inferred. Source and deployment do not exist. The active worktree cannot prove actual host configuration, configured CI or runtime behavior.

## Project Structure

### Documentation (this feature)

```text
specs/001-secure-application-foundation/
├── spec.md
├── checklists/requirements.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── openapi.yaml
│   ├── browser-http.md
│   └── operations.md
├── security-verification.md
├── quickstart.md
├── validation.md
└── tasks.md                 # subsequent $speckit-tasks output
```

### Source Code (repository root, proposed)

```text
pyproject.toml
uv.lock
.python-version               # existing
src/martial_arts_tracker/
├── __main__.py                # operator subcommands and service entrypoint
├── config.py                  # typed configuration and validated paths
├── app.py                     # ASGI registration, status and static interface
├── security.py                # request/Host/origin and safe error policy
├── db.py                      # SQLite connection, identity, revision and lifecycle
└── diagnostics.py             # readiness and redacted operator events
migrations/
├── env.py
└── versions/0001_foundation.py
alembic.ini
frontend/
├── package.json
├── pnpm-lock.yaml
├── src/                       # typed shell, same-origin status client
└── tests/
tests/
├── unit/
├── integration/
├── contract/
├── security/
└── e2e/                       # real Firefox; isolated fixture helpers
Dockerfile                     # pinned Python/Node multi-stage application image
compose.yaml                   # app + Caddy, restricted binds/runtime
deploy/                        # protected profile example, Caddyfile, guarded-compose, host setup docs
scripts/                       # contract export, coverage/inventory and candidate verification entrypoints
.github/workflows/             # approved CI provider; workflows implemented, G04 enforcement pending
README.md                      # existing, sync actual commands
SECURITY.md                    # proposed operational reporting/dependency policy
```

**Structure decision**: Select one Python src-layout package with feature modules introduced when their work is authorized, plus frontend build directory. No unused domain stubs. App and frontend built into one immutable image. Proxy is separate pinned infrastructure image at same origin. Dedicated migration, test and operational configuration ownership. No topological split between client and backend release. No production binaries or tool installation during planning.

## Approved security design and threat model review

Existing [system threat model](../../docs/security/threat-model.md) is the authoritative risk register. This scoped refinement applies the threat-model and secure-design-review procedures to R001 and its selected topology. R001 includes a public minimal shell/status within trusted LAN only. R002 must enforce authenticated server-side authorized access to every protected operation, with its own threat/design review. No single-host exception applies. Application runtime has no internet-dependent providers. Initial classifications follow proposed A-01 restricted secrets, A-09 restricted persistent store/sidecars and A-10 internal sanitized logs (secrets remain restricted). A-11 build artifacts internal with restricted credentials. No training records are preloaded. The aggregate store requires its highest sensitivity. Classifications and protection designs are approved for R001; actual verification remains implementation work.

```mermaid
flowchart LR
    client[Trusted LAN Firefox] -->|IPv4/IPv6 HTTPS 443| fw[Host ingress and Docker-aware firewall]
    bad[Guest / untrusted / internet (IPv4 and IPv6)] -. denied .-> fw
    fw --> edge[Caddy TLS edge 8443]
    edge -->|Mutually authenticated TLS upstream| app[Non-root Python + bundled React]
    app -->|Existing file only| db[(Encrypted app volume)]
    edge --> ca[(Encrypted proxy-only browser CA and TLS volume)]
    edge -->|Proxy client key| pc[(Encrypted proxy credentials)]
    app -->|Server and local probe keys| ac[(Encrypted app credentials)]
    app -->|Sanitized events| logs[(Protected host journal)]
    edge -->|Sanitized events| logs
    op[Authorized home-server operator] -->|Restricted manual review| logs
    op[Authorized home-server operator] -->|Local unlock and guarded lifecycle| db
    op -->|Guarded Compose and diagnostic logs| app
    op -->|Trust root, profile and firewall| fw
    ci[Maintainer / CI review] -->|Locked audited artifacts + provenance| app
```

| Threat / risk | Boundary and proposed preventive/detective/recovery control | Required negative/positive evidence and owner |
|---|---|---|
| TH-001 (unknown likelihood, impact 3. Target conditional Medium) | Approved trusted IPv4/IPv6 address/prefix/interface allowlisting and host/Docker forwarding rules for both families. Only TCP 443. Internal network, protected original source address and authority, strip/spoof-proof forwarded headers, TLS internal CA/fingerprint/valid SAN, no redirect or bypass. Internal mTLS with distinct proxy and local-probe client certificates and verified app server SAN; confirm actual peer/address restrictions and credentials at G02. Browser CA private material proxy-only; dedicated internal issuer private material operator-only, distinct service credentials protected separately. | Operator/reviewer inspect rules, test same-LAN with cert validation, guest/off-LAN/direct backend on both address families and spoofed host/forwarded header denial. Packet and port evidence. |
| TH-008 (critical in system, conditional Medium target) | Reject unexpected body/query/method/path/oversize and unsafe Host, parameter-bound storage commands, no public writes, safe errors, CSP/context-safe output including object-src, base-uri and frame-ancestors none. | Maintainer tests malformed/injection/path inputs, unknown methods and body, unchanged storage, safe client and logs. ADR-008, ADR-009 and ADR-015 limit the approved header omission to enumerated Caddy pre-routing parser and pre-TLS diagnostic responses specified in ADR-008/009/015, with generic bounded plaintext, no reflection or upstream forwarding, HTTP/1.1 close and healthy recovery. All routed responses retain required headers. |
| TH-018 (high, conditional Medium target) | Active protected host storage for DB/journals/temp/staging/secrets/CA. No key readable solely from removed disk. Guard mount identity. Local passphrase unlock. Separate recovery material. Deny unauthorized OS identity reads. Conventional LUKS2 retained under approved V11.3.3 target-gap disposition; require SQLite integrity checks, safe failure on detected corruption and verified recovery. Reassess authenticated storage at R002 G02. USB threat remains R011. | Authorized disposable encrypted device/image lock and removed-disk simulation, inspection of all relevant data/key artifacts without secret, negative unlock/OS permissions, authorized local offline unlock/reboot and recover value. Operator/security reviewer. |
| TH-022 (high, conditional Medium target) | Bounded proxy/app body/header/connection/timeouts, concurrency 32, service resources, DB busy time/transactions, bounded start and logs. | Oversized/slow/rapid requests, saturated concurrency, lock/low-disk test, safe rejection and healthy recovery without loss. Max navigation time confirmed. Maintainer/operator. |
| TH-023 (high, conditional Medium target) | Approved sources/pins/lock review, CI least privilege, stage/final inventories, require fresh full applicable audits, exact candidate and current advisory data under approved source-specific freshness criteria; verify bootstrap provenance before resolution/installation. | Missing, stale, failed scanner/lock drift/graph coverage and provenance test cases fail aggregate gate. Actual candidate reports, reviewed dispositions. Maintainer/reviewer. |
| TH-024 (unknown likelihood, impact 3. Conditional Medium target) | Non-root fixed identities, read-only roots, limited tmpfs/mounts, drop all capabilities, no host sockets/devices/privileged mode, default isolation policy reviewed, proxy/app storage and secrets isolated. | Inspect actual user/permissions/capability/mount config, attempt read unauthorized paths/CA/host/Docker control, confirm no backend port/egress. Operator/reviewer. |
| TH-025 (high, conditional Medium target) | Local health/logs restricted to operator, structured event code/severity/time, bounded actor/target attribution, sanitized messages and correlation. No payload/private paths/keys, bounded persistent host journald, protected access, documented manual incident review and escalation, approved R001-only V16.4.3 target-gap disposition. Reassess before R002 G02. | Simulate failures, attempt ordinary OS/client log reads, inspect no sensitive sentinels in logs, verify actual diagnostic signal when app down. Operator/reviewer. |
| TH-026 (high, conditional Medium target) | Explicit init, identity-checked existing-only DB, migration head and maintenance lock, no silent incompatible upgrade/reset, verified pre-change recovery copy and compatible candidate. | Synthetic DB failure, absent/locked/wrong volume/revision, repeated/concurrent init, candidate replacement, migration failure and verified logical recovery. Maintainer/reviewer. |
| TH-027 (medium, conditional Low target) | Bundle frontend resources locally, trusted local TLS/no external DNS dependency, images preloaded, offline local manual unlock/start, no runtime CDN/egress. | Fresh browser navigation and service restart while WAN blocked, full reboot+unlock while offline, traffic recording confirms no app-required external requests. Operator/reviewer. |

Risk ratings are from the system register. Proposed target controls do not lower current residual risk. Additional explicit residual risks: compromised trusted LAN client and unlocked host/root/Docker operator, stolen unlock material, CA loss/recovery, single-server outage and local denial of service. Threats not scoped to R001 business workflows and account operations are evaluated under the assigned roadmap features. G02 must accept design decisions and applicable risk dispositions, and G04/G05 require verified mitigation evidence. Only the two explicitly maintainer-approved R001-scoped ASVS target gaps are accepted; see the validation record. No other risk acceptance is inferred.

### OWASP verification scope

Use ASVS 5.0.0 Level 2 as proposed risk-based target for this local application progressing to restricted account/assessment data. Use the official [versioned ASVS requirements](https://github.com/OWASP/ASVS/tree/v5.0.0/5.0/en) and [TLS](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html) / [header](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html) guidance. Applicable chapters include V1 encoding/injection, V2 validation/business logic as it relates to input/limits, V3 web frontend security, V4 API/web service, V11 cryptography, V12 secure communication (e.g. v5.0.0-12.1.1 protocol versions and 12.1.2 ciphers), V13 configuration, V14 data protection, V15 secure coding/architecture and V16 logging/errors. Verify trusted local certificate and no external-facing exposure. Publicly trusted certificate requirement for external-facing services is inapplicable to the LAN-only profile if verified. V5 uploads, V6 authentication, V7 session management, V8 authorization of protected app resources, V9 tokens and V10 OAuth/OIDC are absent from R001, with role/auth scope to be reviewed in R002. V8 applies to denial/no protected operations and host/operator access. No ASVS certification/compliance claimed. The [security verification matrix](security-verification.md) enumerates all 253 Level 1/2 requirements with proposed applicability, N/A rationale, task mapping and positive/negative verification methods. The maintainer approved internal mTLS, tracker.home.arpa/HSTS, host journald and maintenance targets on 2026-12-17. The maintainer also approved two R001-only ASVS target gaps (V11.3.3 conventional LUKS2 ciphertext integrity and V16.4.3 host journald/manual detection and separation). Retain all constitutional controls, verify their actual design and record approval scope at G02. Reassess both before R002 G02/account data or authenticated activity. Use the approved targeted packaged DAST and frontend static security rules specified there. Use source IDs and version. Host protection, CI and removed-disk tests supplement web security requirements.

## Python Engineering Standards Check

Constitution 1.0.0 approved. Engineering standards 0.1.0 remain proposed. The R001-specific controls below are approved by the maintainer as the feature implementation baseline on 2026-12-18; G03 verification is complete; actual integration/release enforcement remains pending. Preserve all mandatory constitution and stricter approved obligations. Commands and current toolchain are documented in [quickstart.md](quickstart.md).

| Controls | Applicability / scope | Planned enforcement and evidence |
|---|---|---|
| PY-01 (P01/P03/P05) | Python 3.13, one declared target platform initially. Confirmed stack, exact patch and compatible locks | `requires-python`, `.python-version`, pinned images, uv/ppnpm lock and actual platform/version manifest. Support review. Pending. |
| PY-02 (P01/P03/P11–13) | src layout, context, versioned spec, evidence and safe excluded artifacts | Review planned tree and tracked files, lockfiles tracked, no secrets/temporary reports in Git, handoff and docs. Pending. |
| PY-03 (P05/P07/P14) | Runtime and dev/tool groups, frontend and controlled build stage | `uv lock --check`, `uv sync --locked --no-default-groups --group dev --no-build`, prod no dev groups, `pnpm install --frozen-lockfile --ignore-scripts` with locked reviewed scripts. Verify exact lock, wheel-only with build graph otherwise separately controlled/audited. Pending. |
| PY-04 (P03/P05/P10) | All Python production source, types, tests. Frontend quality equivalent | Ruff target py313 line length 100, rules E4/E7/E9/F/I/UP/B/SIM/S, test assertion justified exceptions only, strict mypy `src`, `migrations`, `scripts`, ShellCheck on the Bash guard, ESLint/TypeScript. Zero unresolved. Pending. |
| PY-05 (P04/P05/P02) | All tests incl. unit/integration/contract/security/E2E, test-first. 80% minimum combined branch-enabled Python coverage across owned `src/martial_arts_tracker`, `migrations` and `scripts` (production and operational/tooling code). 90% each security-critical `src/martial_arts_tracker/config.py`, `security.py`, `db.py`, `diagnostics.py`, `app.py`, `__main__.py`, `migrations/env.py`, `migrations/versions/0001_foundation.py`, `scripts/verify_candidate.py`, `scripts/check_coverage.py`, and `scripts/verify_contract.py`. Each full file, including uncovered lines. Expected inventory must match report, including executable scripts and migrations exercised under coverage. Bash guard is checked with ShellCheck and full positive/negative behavior tests, outside Python coverage. Any security-critical additional owned module added in implementation is included before gate. Frontend 80% each lines, branches, functions, statements across owned `frontend/src`, examine all files. | Full pytest and Vitest, coverage JSON/XML, compare expected file manifest and enforce per-file floor (no missing/empty scope), actual Firefox tests, 100% required tests, no unexplained skips/xfails. No coverage denominator manipulation/omitted code. Pending. |
| PY-06 (P02/P08/P13) | LAN/HTTPS, input/output, storage, secret and data protection, host/CI, secure defaults. No protected role endpoints or uploads in R001 | Security design review, ASVS scope, CLI and HTTP denial/failure/removed-disk/host tests, human review. Pending. |
| PY-07 (P02/P07/P14) | All resolved graphs and candidate provenance, SAST, secrets, artifact/config checks | Reviewed pinned Bandit (all owned Python), Ruff security checks, ShellCheck (guard), frontend ESLint security rules and review, targeted automated packaged DAST, Gitleaks, pip-audit, pnpm audit, Trivy and inventory reconciliation. G04 affected graphs fresh, G05 all fresh. Zero unresolved blocking findings. Pending. |
| PY-08 (P06/P08) | HTTP/CLI contracts, DB migration, startup/recovery | Per-endpoint contract sync/test, generated-schema drift, tests including incompatible/missing store, actual schema migration and recovery evidence. Initial version has no prior supported schema. Pending. |
| PY-09 (P09/P10) | Structured local logs/readiness, 5 s max navigation, resource and fault bounds | Measured online/offline stable Firefox. Documented actual environment, bounded concurrency/disk/recovery tests. Pending. |
| PY-10 (P02/P13) | Runtime AI/agentic controls NOT APPLICABLE, no AI features or dependencies | Review runtime/dependency scope. P13 Codex engineering obligations still apply. |
| PY-11 (P11/P13) | Feature branch, reviewed PR, no unauthorized integration, preserve evidence | `git status`, pointer/worktree, pinned candidate and review/authorization, handoffs. Pending implementation/integration. |
| PY-12 (P07/P14) | Controlled app and proxy images. Full actual CI and release provenance | Pinned stages/tools/actions and base digests, two clean builds, SBOM/inventories for stages and final, tests/scans/reviews, branch protection required aggregate, gate decisions. Pending. |
| PY-13 (P12/P15) | README/SECURITY, architecture/ADR, contracts and operations/documentation sync. RCA triggered by real failures | Review actual docs and candidate evidence in G03/04. RCA where triggered. Retention policy before feature completion. Pending. |

### CI and candidate enforcement

Approved required statuses `python-quality`, `python-tests`, `frontend-quality`, `security-static`, `dependency-audit`, `feature-verification`, and one always-running aggregate `integration-readiness`, with separate `release-verification`. CI on actual PR merge candidate, updated against base (or `merge_group` when enabled). Read-only token by default, approved immutable action SHAs, controlled runner image/tool/runtime versions and no secrets from untrusted PRs. Required statuses must be configured on protected integration branch, no bypass. Aggregate consumes actual job outcomes and candidate/reviewer evidence (including host/Firefox tests), fails missing/skipped/failed checks or stale revision, no unconditional success overrides. Exact merge and release identities verified before decision. Freeze the candidate and store immutable revision-bound evidence through the committed validation index; record actual decisions in the PR/release evidence and reconcile tracked documents separately. No evidence-only edits to the candidate under evaluation. A separate release workflow reruns all applicable checks and all graph audits even when dependency state is unchanged. Release remains pending until authorization. GitHub Actions is approved; actual remote and protected branch rules require configuration and verification before G04. The GitHub origin exists and branch protection remains subject to G04 verification. [Quickstart](quickstart.md) defines proposed commands, inventory scope and failure semantics. ADR-017 approves encrypted public artifact transport, external restricted raw evidence, protected maintainer-reviewed environment and strict protected main with independent agent reviews recorded in the exact candidate evidence. Use reviewed automation for candidate manifest/evidence and approval, do not assert enforcement from this plan.

ADR-018 introduces an unprivileged `review-binding` prerequisite after the five initial CI checks. The exact run/attempt evidence ref supplies an immutable review commit and ciphertext SHA-256 as job outputs before the protected environment can request approval. The protected decoder verifies those values and the existing candidate and review identities. Review binding is included in the aggregate; the seven approved branch-protection status names remain required.

## Implementation sequencing and acceptance traceability

The following change groups define dependencies and acceptance boundaries for subsequent task generation. No implementation task IDs are assigned here. Each behavior-changing task must include test-first expected failure, actual verification, endpoint contract and affected documentation update/verification in the same change, applicable security controls and evidence. Each group depends on approved prerequisites. Isolated parallel work only after shared interfaces/locks agreed.

| Group and prerequisite | Requirements | Files / responsibility | Acceptance and evidence |
|---|---|---|---|
| A. Approved design/profile and engineering baseline | FR-010–012, SC-004/006 | manifests, `.python-version`, locks, test and quality config, documented commands, reviewed CI infrastructure/graph audit plan | Supported/patched versions, exact resolved inputs, lock checks and required CI configuration identified, graph coverage manifest/gate negative tests. |
| B. Storage lifecycle (A) | FR-004–007/009/013, SC-002/003 | `config.py`, `db.py`, `__main__.py`, migrations, CLI contract, focused tests | Explicit no-clobber init, schema/identity constraints, mount/locked/missing/incompatible guards and synthetic fixture persistence/recovery, operator-only CLI. |
| C. Read-only HTTP/UI (A/B) | FR-001–003/008–009/013, SC-001/005/006 | app/security/diagnostics, UI, browser/OpenAPI contract, tests | Minimal ready shell/API, safe unavailable, no admin/test routes, input/host/size/method denial, generated contract diff and behavior in same change, local assets. |
| D. Packaging, guarded ingress and protected storage (A–C) | FR-002–003/005–007/009–010/013, SC-001/003/004 | Dockerfile, Compose, Caddyfile, guarded lifecycle, profile docs, tests | Non-root runtime, audited pins and stages, trusted TLS/LAN filtering, no backend publication, authorized offline restart/reboot/unlock and removed-disk isolation, controlled fail-safe startup, preserved marker. |
| E. Candidate verification and documentation (A–D) | FR-001–013, SC-001–006 | tests, candidate scripts, CI, README/SECURITY, architecture/ADR/contract synchronization, validation | Full positive/negative coverage, real Firefox timings, two clean builds same inputs, complete candidate audit scope/manifest, required status checks and controlled failure behavior, reviews. |
| F. Gate decisions (E) | FR-011/012, SC-006 | validation, reviewer evidence, approved integration/release workflows | G03 accepted tasks. G04 fresh actual merge candidate audit and full review, G05 separately fresh all release graphs and release approval. Never assume pass from an earlier check. |

R001 has no hard feature prerequisites. Downstream R002 relies on its trusted ingress, storage, service contract and reproducible build. Do not expand to account functionality. R011 relies on active-storage boundaries and schema, retains backup/restore and USB media protection. Review affected downstream plans once R001 integrated.

## Complexity Tracking

No unjustified constitutional violation identified in the design. Two runtime services are justified by separated TLS termination and one application image. Encryption/guarded mount and audit scope directly implement approved security requirements. No constitutional exception is adopted. The two explicitly approved R001-only ASVS gaps are documented with controls and R002 review milestone. Maintain explicit approval conditions in G02.
