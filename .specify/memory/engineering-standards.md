# Python Secure Software Engineering Standards

**Version:** 0.1.0 (proposed)  
**Date:** 2026-12-14  
**Owner:** Project maintainer  
**Repository path:** `.specify/memory/engineering-standards.md`  
**Parent authority:** `.specify/memory/constitution.md` (P01–P15; G01–G05)

## 1. Purpose, scope and authority

This standard operationalizes the Secure Software Engineering Constitution for Python projects using Spec Kit and Codex. It applies to application code, libraries, command-line tools, services, AI/agentic systems, tests, migrations, build tooling and deployment artifacts. It defines measurable controls, default tooling, evidence and integration gates. It does not replace feature requirements, approved ADRs or the constitution.

- **MUST / MUST NOT:** binding after adoption. **SHOULD:** expected unless a documented justification exists. **MAY:** optional.
- The constitution prevails if this standard conflicts with it. Existing stricter approved project requirements remain in force. Agents MUST surface conflicts rather than silently choose the weaker rule.
- Controls marked conditional apply when the feature or deployment exposes the relevant capability or risk. Non-applicability MUST be recorded with evidence or rationale. An unavailable tool is not a reason for non-applicability.
- The maintainer MUST approve this profile, project-specific values and exceptions before treating it as binding. Agents MUST NOT approve their own exceptions. An exception is possible only where the parent requirement permits it.
- Commands below are the reference implementation for a `src/`-layout, uv-managed repository. Existing projects MUST adapt paths, locked tooling, extras and environments before executing them. Example thresholds are proposed defaults, not existing project measurements.

## 2. Project baseline and technology decisions (PY-01; P01, P03, P05)

| Area | Default standard | Acceptance condition |
|---|---|---|
| Runtime | CPython 3.13, current supported security-patched release | Runtime and CI versions documented and supported; compatibility verified |
| Other Python versions | Supported versions selected by ADR/plan where needed | `requires-python`, tooling target, CI matrix and deployment agree |
| Dependencies | uv and committed `uv.lock` | Lock is consistent with declared dependencies; clean install succeeds |
| Project metadata | `pyproject.toml` | Runtime constraints, dependencies, tooling config and packaging metadata explicit |
| Formatting/linting | Ruff | Zero unresolved violations under configured policy |
| Static typing | mypy | Zero unresolved errors in owned production code |
| Tests | pytest + pytest-cov | All required suites pass; coverage gates met |
| Security analysis | Bandit (Python SAST), pip-audit (SCA), Gitleaks (secrets) | Required scans complete; findings dispositioned |
| API contracts | OpenAPI for HTTP APIs; typed/documented interfaces otherwise | Contract matches implementation in the same change |
| Database | SQLAlchemy/Alembic for relational applications, if selected | Transactions and migrations reviewed and verified |
| Release | CI, versioned artifacts, SBOM where applicable | Candidate-specific evidence and approval |

The project MUST record its supported Python versions, OS/architecture targets, entry points, dependency manager, build backend (if packaging), test suites, required external services, deployment model, data classification, security verification tools and performance objectives. Use `plan.md` Technical Context and the project context/architecture documents; do not duplicate requirements. Libraries MUST test each supported Python minor version (at minimum the minimum and maximum if a maintainer-approved matrix justifies omissions). Applications MUST test the deployed runtime and environment. End-of-life Python versions MUST NOT be introduced. Existing unsupported runtimes require remediation before a compliant release.

## 3. Repository layout and context (PY-02; P01, P03, P11, P12, P13)

```text
repo/
├── AGENTS.md
├── pyproject.toml
├── uv.lock
├── .python-version
├── README.md
├── SECURITY.md
├── .gitignore
├── .specify/memory/
│   ├── constitution.md
│   └── engineering-standards.md
├── .context/
│   ├── PROJECT.md
│   ├── CONSTRAINTS.md
│   ├── KNOWN_ISSUES.md
│   ├── LESSONS_LEARNED.md
│   ├── checkpoints/
│   └── handoffs/
├── specs/<feature>/
│   ├── spec.md
│   ├── plan.md
│   ├── tasks.md
│   ├── validation.md
│   └── contracts/
├── docs/architecture.md
├── docs/adr/
├── docs/security/
├── src/<package>/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   ├── security/
│   └── e2e/
└── .github/workflows/
```

The `src/` layout is the default for new packaged projects; existing layouts may be retained with justification. Create conditional directories when applicable. Ignore virtual environments, caches, local secrets, generated coverage and scan reports (except intentional sanitized evidence). Never ignore source, required lockfiles or approved Spec Kit artifacts. `.env.example` MUST contain placeholders only. Operational context can be committed only if sanitized and intentionally shared; otherwise use the approved shared context store. Do not assume a worktree can see another worktree's local files.

## 4. Environment, packaging and dependencies (PY-03; P05, P07, P14)

- Declare runtime dependencies in `[project]` and development tools in `[dependency-groups]`; optional features belong in explicit extras. Keep production dependencies separate from development/test tooling.
- Commit the application lockfile and pin CI/build tool versions or immutable revisions. Record Python patch version, target platform and artifact/base image identity for release reproduction. Lock build-system dependencies separately or use a controlled, pinned build environment when packaging; `uv.lock` alone does not guarantee reproducible isolated builds or OS packages.
- Install in a per-worktree virtual environment. Never install project dependencies into system Python. Use approved package indexes; do not add arbitrary registries or unreviewed Git dependencies. For private indexes, configure explicit package-to-index mapping and secure credentials outside Git.
- New dependencies require necessity, alternatives, provenance, license, maintenance and transitive-risk review. Review lockfile changes, not just direct package declarations. No unrestricted auto-updates, unsafe installation scripts or unapproved network use.
- CI MUST reject inconsistent lockfiles, use locked installs and verify a clean checkout. It MUST NOT regenerate a lockfile to make checks pass.

Initial setup (maintainer-authorized, network access required; merge rather than replace existing metadata):

```bash
uv python pin 3.13
uv add --dev ruff mypy pytest pytest-cov bandit pip-audit
uv lock
uv sync --locked --no-default-groups --group dev
```

Routine validation setup:

```bash
uv lock --check
uv sync --locked --no-default-groups --group dev
uv run --no-sync python --version
```

For production dependency installation use `uv sync --locked --no-default-groups` plus the approved runtime extras/groups. Do not include the dev group in a production image. A non-uv project MUST document equivalent locked installation and audit procedures; no forced package-manager migration is implied.

## 5. Implementation, style and typing (PY-04; P03, P05, P10)

- Follow PEP 8, established project conventions and the configured Ruff formatter. Use explicit imports, coherent modules, meaningful names, small composable functions and explicit error handling. Separate transport/UI, domain logic and infrastructure where justified; a small CLI does not require a distributed or multilayer architecture.
- Public functions, methods and interfaces MUST declare parameter and return types. New or materially changed production code MUST be type-checked. Use `Protocol`, typed data classes or validated models where they clarify boundaries. Type hints are not runtime validation of external input.
- Avoid bare `except`, swallowed errors, mutable default arguments, import-time I/O and unintended global mutable state. Catch specific exceptions; preserve causal context without leaking sensitive details. Use context managers for resources.
- `Any`, casts, `# type: ignore`, `# noqa`, lint/SAST exclusions and coverage exclusions MUST be scoped, justified and reviewed; no broad suppressions to make a gate pass. Unused suppressions MUST be removed.
- Prefer standard-library or existing maintained facilities to speculative abstractions. Refactoring MUST preserve externally observable behavior unless an approved specification explicitly changes it.

Reference `pyproject.toml` sections (merge with project metadata; `src` and `tests` must exist, adjust package paths as required):

```toml
[tool.ruff]
target-version = "py313"
line-length = 100

[tool.ruff.lint]
select = ["E4", "E7", "E9", "F", "I", "UP", "B", "SIM", "S"]

[tool.ruff.lint.per-file-ignores]
"tests/**/*.py" = ["S101"] # pytest assertions are intentional

[tool.mypy]
python_version = "3.13"
files = ["src"]
strict = true
warn_unused_ignores = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "--strict-markers --strict-config"
markers = [
  "integration: exercises real component boundaries",
  "contract: verifies published interface behavior",
  "security: verifies security and abuse-case requirements",
  "e2e: verifies complete user workflows",
]

[tool.coverage.run]
branch = true
source = ["src"]

[tool.coverage.report]
fail_under = 80
show_missing = true
precision = 2
```

Strict mypy is the new-project default; for existing codebases a maintainer-approved staged remediation plan MUST explicitly define scope and prevent new typing regressions. Do not weaken the parent constitution. Ruff's security checks supplement, rather than replace, SAST and manual review.

```bash
uv run --no-sync ruff format --check .
uv run --no-sync ruff check .
uv run --no-sync mypy
```

## 6. Testing and quality thresholds (PY-05; P04, P05, P02)

| Measure | Proposed minimum |
|---|---|
| Required test pass rate | 100%; no unexplained skips or xfails |
| Overall production-code coverage | 80% combined statement/branch coverage |
| Security-critical module coverage | 90% combined statement/branch coverage across explicitly identified module scope |
| Security control verification | All applicable security acceptance criteria tested, including negative paths |
| Lint and type errors | 0 unresolved |
| Regression tests | Required for each fixed defect unless permitted exception/limitation documented |

Coverage.py's branch-enabled percentage combines statement and branch opportunities; these are not separate 80%/90% branch-only guarantees. The plan MUST list security-critical module paths (e.g., authorization, credential handling, tenant isolation, policy enforcement) or justify N/A. Apply the 90% gate to each designated module or coherent package as documented, not a hand-picked subset. Coverage is a floor, not proof of correctness. Existing lower coverage cannot be called compliant without a constitution-permitted, approved disposition.

- Unit tests MUST isolate business logic; integration tests MUST exercise relevant real boundaries (database, API, queue, filesystem); contract tests MUST verify externally visible behavior; end-to-end tests MUST cover critical workflows where applicable.
- Tests MUST cover valid, invalid, boundary and failure cases. Security tests MUST include unauthorized, insufficient privilege, cross-tenant and malformed inputs when relevant. Test retries, concurrency and timeouts where behavior depends on them.
- Tests MUST be deterministic, use synthetic data and isolated infrastructure, avoid production credentials/data, and clean up their resources. Mock external services at the boundary; do not mock away the security control being verified.
- Required external services and setup commands MUST be defined in `quickstart.md` or repository test docs. A skipped required suite, zero collected tests or missing service is BLOCKED/FAIL, not PASS. Expected skips/xfails require explicit scope and rationale; they cannot substitute for mandatory evidence.

```bash
# Full suite; provision authorized test dependencies first.
uv run --no-sync pytest --cov --cov-report=term-missing \
  --cov-report=xml --cov-fail-under=80
# Example only: replace with each actual security-critical module/package.
uv run --no-sync coverage report \
  --include='src/my_package/auth/*' --fail-under=90
```

The module coverage gate MUST also verify that all designated files are represented in the report; an empty/missing scope is not a pass. For split CI jobs, combine compatible coverage data for the same candidate before enforcing the total. Use pytest markers to organize tests, not to silently exclude required checks. A task-level targeted pass does not replace the integration/release suite.

## 7. Application security and privacy (PY-06; P02, P08, P13)

Security impact assessment is mandatory for new features. Material changes to trust boundaries, authentication, privileges or sensitive data flows require threat modeling (STRIDE or equivalent) and security design review. Document applicable OWASP ASVS 5.0.0 requirements for web applications; use risk-based level selection (Level 2 is the proposed default for authenticated applications handling sensitive data). Do not claim ASVS compliance based on a scanner alone.

| Control area | Binding Python implementation standard where applicable |
|---|---|
| Input and output | Validate external data types, lengths, ranges and schema; use context-appropriate output encoding; do not rely on typing alone. |
| SQL/ORM | Parameterized queries or safe ORM expressions; allowlist dynamic identifiers; no untrusted SQL interpolation. |
| Authorization | Server-side, deny-by-default, object/function-level checks; scope database queries by authorized subject/tenant; test bypass attempts. |
| Authentication | Use maintained framework/provider implementations; validate token signature, issuer, audience, expiry and intended use; rate-limit abuse; protect session cookies and CSRF where applicable. |
| Secrets and crypto | Approved secret storage; `secrets` for security tokens; maintained crypto libraries, suitable password hashing (e.g., Argon2id); TLS verification enabled; no custom crypto. |
| Execution | No untrusted `eval`, `exec`, shell interpolation or unsafe deserialization (`pickle`, unsafe YAML loading); use argument arrays and `shell=False` where subprocesses are necessary. |
| Files and uploads | Constrain resolved paths and symlinks, enforce size/type limits and safe archive extraction; prevent traversal and unauthorized access. |
| Network and SSRF | Authorize destinations, restrict egress, validate redirects and resolved addresses where needed, block unauthorized internal endpoints; timeouts and response-size limits. |
| Errors and logs | Safe client errors; redact sensitive data; no credentials, tokens or raw sensitive payloads in logs, traces or context. |
| Privacy | Data minimization, classification, access isolation, encryption, retention/deletion and synthetic test data. |
| Availability | Bound requests, retries, queues, pagination and resource use; rate limiting where abuse is plausible. |

Use `$threat-model`, `$secure-design-review`, `$security-review`, and `$security-test-generation` as applicable. Record identified threats, control requirements, test cases, residual risk and evidence. Review each affected endpoint/operation for applicable security categories. The absence of a scanner finding is not proof of absence of a vulnerability.

## 8. Security verification and dependency audit (PY-07; P02, P07, P14)

| Check | Minimum cadence | Acceptance |
|---|---|---|
| Ruff security rules + Bandit | Each integration candidate; affected code during development | No undispositioned findings; confirmed violations resolved or explicitly permitted risk acceptance |
| Gitleaks | Each PR and release; full reachable history at onboarding and periodically | No unresolved real secret exposure; revoke/rotate confirmed exposed secrets |
| pip-audit | Before merging dependency changes and freshly before every release; recommended every PR | All relevant resolved graphs covered; no known applicable unaccepted vulnerabilities |
| Manual code/security review | Material/security-sensitive changes | No unresolved blocking findings |
| DAST / API abuse testing | Deployed HTTP service or material attack-surface change, as defined in plan | Applicable checks pass in authorized environment |
| Container / IaC scanning | Affected deployable image/infrastructure | Actual candidate reviewed; no unaccepted applicable findings |
| SBOM and provenance | Production release artifacts, where applicable | Inventory matches actual artifact and release revision |

Record every finding, including low severity, with triage and applicability. A scanner crash, unreachable vulnerability feed, skipped package or incomplete target coverage MUST be handled as missing/inconclusive evidence unless independently resolved. False positives require evidence; accepted risk is not a false positive. No blanket severity or rule exclusions. Confirmed exploitable vulnerabilities require the parent's permitted risk acceptance or remediation. Never silently suppress vulnerability identifiers.

Reference commands (run after locked sync; install Gitleaks separately at a verified pinned version):

```bash
uv run --no-sync bandit -r src -f json -o bandit-report.json
gitleaks git . --redact --report-format json --report-path gitleaks-report.json
```

Gitleaks example scans available Git history; CI MUST fetch the required history and also scan staged/uncommitted content where relevant (`gitleaks dir` with a reviewed scope/config). Secret reports may still contain sensitive metadata; restrict access. Do not interpret scanner exit codes as a final risk disposition without inspecting results.

Audit the exact resolved dependency sets, not an unconstrained `requirements.in` or `pyproject.toml`. For a conventional single-package uv project without runtime extras or local/VCS dependencies:

```bash
# Runtime graph (without development/default groups)
uv export --locked --no-default-groups --no-emit-project \
  --format requirements-txt -o audit-runtime.txt
uv run --no-sync pip-audit --require-hashes --disable-pip \
  -r audit-runtime.txt -f json -o audit-runtime.json

# Runtime plus development tools
uv export --locked --no-default-groups --group dev --no-emit-project \
  --format requirements-txt -o audit-dev.txt
uv run --no-sync pip-audit --require-hashes --disable-pip \
  -r audit-dev.txt -f json -o audit-dev.json
```

Run each audit independently and preserve exit status; an audit with findings may exit nonzero. The no-resolution/hash mode consumes pinned requirements without re-resolving packages; it does not prove artifact integrity or scan every platform automatically. Run per supported deployment/build environment and extras/group combination (markers are evaluated for the running environment). For workspaces, private indexes, VCS/local packages or entries without usable hashes, use an approved equivalent audit of the installed or exported resolved graph; document excluded/local code and alternate review. Audit other lockfiles (frontend, tooling), OS and image packages independently. Include build dependencies in scope as applicable. The audit output is not a complete container/artifact SBOM.

Freshness means executed against the actual proposed merge or release candidate, with current vulnerability data, during the corresponding gate. A prior task's successful audit MUST NOT satisfy a later release gate. Record lockfile/artifact digest, target environment, audit tool/version, timestamp, exit status, advisories, skipped packages, disposition and evidence. Use restricted artifacts rather than committing sensitive raw reports. Network access MUST be authorized, not silently enabled by an agent.

## 9. Interfaces, data and migrations (PY-08; P06, P08)

### HTTP APIs and other interfaces (conditional)

- Choose a maintained framework according to requirements; FastAPI and Pydantic are the proposed default for typed JSON APIs, not a universal mandate. Declare schemas for requests, responses and errors, status codes, authentication and authorization, pagination/limits and compatibility expectations. Never return internal persistence entities or secrets by default.
- For each changed endpoint, verify or update its OpenAPI contract **in the same change** as its implementation. A final documentation synchronization task verifies the complete contract; it is not a substitute for endpoint-level synchronization. Test representative success and error responses against the contract, and detect breaking changes against the approved baseline. Framework-generated contracts MUST be reproducibly exported or otherwise versioned and diffed; document the actual generation command.
- For CLI/public libraries, document arguments, exit codes, error semantics, public signatures and compatibility commitments. Machine-readable schemas are required for material message/event interfaces where applicable. Changes to public interfaces require consumer-impact review and approved migration/versioning strategy where breaking.
- Use `$api-contract-review` and `$documentation-sync` for applicable changes. Contract verification MUST cover behavior, not only syntax or generated-document equality.

### Persistence and migrations (conditional)

- Enforce data integrity through database constraints where supported and application validation as appropriate. Use explicit transaction boundaries and rollback on failures. Protect tenant scoping and concurrent modifications; verify isolation/idempotency when required. Do not treat an ORM as sufficient authorization.
- SQLAlchemy 2.x conventions and Alembic are preferred for new relational services if compatible with approved architecture. Migrations MUST be reviewed, versioned and tested against a representative database engine/version (not just SQLite if production is PostgreSQL).
- Validate clean installation and upgrade from the supported prior schema on synthetic representative data, data preservation, constraints/indexes, schema drift, deployment order, compatibility and locking. Verify downgrade or a tested forward-recovery/restore plan for irreversible changes. Document backup and recovery before executing destructive migrations. Agents MUST NOT run production migrations without separate authorization.
- For an Alembic project, example checks are `uv run --no-sync alembic heads`, `uv run --no-sync alembic upgrade head`, and `uv run --no-sync alembic check` on an authorized disposable database, with project-specific upgrade/recovery tests. An upgrade on an empty database alone is insufficient; use `$migration-review`.

## 10. Reliability, observability and performance (PY-09; P09, P10)

- Services MUST have actionable structured logs, suitable readiness/liveness semantics, documented dependencies and graceful shutdown. Use correlation IDs for request/agent execution where appropriate. Security events MUST record actor, action, target, outcome and timestamp as permitted by data policy; protect access and retention. Avoid high-cardinality sensitive labels.
- External requests MUST have explicit timeouts; retries MUST be bounded with backoff/jitter where appropriate and safe idempotency semantics. Asynchronous code MUST avoid blocking the event loop with synchronous I/O; tasks MUST have cancellation, lifecycle and resource bounds. Handle partial failures and clean up connections/files.
- The feature plan MUST define relevant performance objectives and their measurement environment, workload, test data size, concurrency and percentile/metric. For services, consider p95 latency, error rate, throughput, resource use and recovery objectives; for CLI/batch, consider runtime, peak memory, input limits and failure recovery. No universal latency or availability target is imposed.
- Performance-sensitive changes MUST be measured against the approved baseline and target; regressions beyond the agreed tolerance block integration unless properly dispositioned. Query limits, indexing and access patterns MUST be verified where applicable. Caching MUST preserve authorization and consistency. Use `$architecture-review` and `$root-cause-analysis` as appropriate.

## 11. AI and agentic Python applications (PY-10; P02, P13; conditional)

For LLM applications, CrewAI-style multi-agent systems, RAG pipelines and MCP-connected tools:

- Inventory models, providers, data sources, indexes, memory stores, tools, actions, credentials, trust boundaries and data transfers. Maintain explicit tool authorization outside the model; validate typed tool arguments against allowlists, user/task scope and resource ownership.
- Treat prompts, retrieved text, tool responses, skill instructions and model output as potentially hostile data. Do not execute generated Python, shell commands, SQL or network actions without authorized validation and containment. No model-only authorization checks. High-impact actions require the configured approval gate, not self-approval by another agent.
- Enforce retrieval and memory authorization at read/write boundaries, including tenant isolation and provenance; prevent unverified discoveries or retrieved instructions from becoming authoritative policies. Control context retention, secret redaction, provider disclosure and outbound data.
- Establish maximum tool calls, iterations, execution time, token/cost budgets and concurrency; define safe termination, retry and failure modes. Keep agent credentials least-privileged and scoped to the task. Assess third-party skills and MCP tools before enabling them.
- Record model identifier/version, prompt/tool/config revisions, evaluation dataset and execution conditions. Define measurable functional and security evaluation acceptance criteria before implementation; include prompt injection, unauthorized tool use, unsafe output, retrieval leakage, memory poisoning and budget exhaustion cases. Use deterministic checks for hard constraints and document stochastic evaluation methodology and limitations. Use synthetic test data; no production abuse testing without authorization.
- Use `$ai-security-review`, `$check-skills`, `$threat-model`, and `$security-test-generation`. Live external evaluation requires approved endpoints, budget and credentials; unavailable evaluation is BLOCKED if mandatory.

## 12. Version control and concurrent sessions (PY-11; P11, P13)

- New features MUST use dedicated Git branches created via the installed Spec Kit workflow. Proposed default naming: `feature/{number}-{slug}` if the configured Git extension supports it; otherwise use the approved repository convention (e.g., `001-feature-name`). Record it in the repository's `AGENTS.md`. Never assume branch naming alone determines the active Spec Kit feature.
- Before changes, inspect `git status --short`, `git branch --show-current`, `git worktree list`, and the active feature directory. Verify `.specify/feature.json` and, when set, `SPECIFY_FEATURE_DIRECTORY`; confirm they refer to the intended branch's specification. Respect existing user changes.
- Concurrent agents MUST use isolated worktrees or equivalent isolation and explicit task ownership. Do not write into another agent's worktree. Coordinate shared contracts, dependency lockfiles, migrations and integration order. Shared operational state requires explicit synchronization; commits, uncommitted files and native Codex memories are not live shared state.
- Commit coherent changes, using Conventional Commits unless the repository adopts a different convention. Preserve specs, plans, tasks and required evidence with feature changes. Agents MUST NOT commit, push, merge, delete branches or deploy without authorization. Reviewed pull requests and protected integration branches are the default; automated approvals must be explicitly authorized. A model review does not constitute independent human approval.
- Persist session-owned checkpoints/handoffs in `.context/checkpoints/` or `.context/handoffs/` (or an approved shared store). Include branch, worktree, base/current revision, task ID, changed/uncommitted files, commands/results, blockers and next steps. Use `$context-maintenance` to reconcile verified durable discoveries. No credential or sensitive payload storage; never treat handoffs as new authorization.

## 13. Build, CI and release (PY-12; P07, P14)

### CI requirements

CI MUST execute the appropriate commands against a clean checkout of the actual merge candidate; for merge queues, verify the queued candidate. Do not rely on successful local runs alone. The following checks are proposed stable status names (not existing workflows):

| Required status | Implementation |
|---|---|
| `python-quality` | Locked environment, Ruff format/lint, mypy |
| `python-tests` | Required tests and coverage thresholds; applicable runtime matrix |
| `security-static` | Bandit and secret scanning; reviewed dispositions |
| `dependency-audit` | Exact resolved graphs; required at dependency merge/release, recommended every PR |
| `feature-verification` | Requirements, contract, migration, security and other applicable acceptance evidence |
| `release-verification` | Candidate-specific build, audit, SBOM/artifact checks and approval |

Implement status checks as real CI jobs and configure branch protection; naming these jobs in a document is not enforcement. Use a required aggregate status for conditional jobs so required checks cannot silently disappear. CI MUST pin actions to reviewed immutable commit SHAs, pin tooling and runtime versions, minimize token permissions, keep secrets out of untrusted PR workflows, and restrict caches/artifacts and publishing credentials. Required findings/approval logic MUST fail closed. For scanners returning findings, preserve report and exit status and use an approved explicit disposition mechanism; never use unconditional `continue-on-error` or `|| true` as a pass.

### Build and release requirements

- For distributed Python packages, build a wheel and sdist (`uv build` in an approved controlled build environment), validate metadata (`twine check dist/*` if installed/pinned as a dev tool), install and smoke-test the wheel in a clean environment, verify supported platforms and record artifact SHA-256 digests. For a source-only application, use its documented build/deployment artifact and equivalent smoke test. Keep `dist/` clean to avoid stale artifacts.
- For containerized applications, use verified/pinned base image digests, minimal runtime packages, multi-stage builds where beneficial, non-root execution, no embedded secrets, appropriate resource and filesystem restrictions, and actual image scanning. Test the final image rather than only the source environment. Use `$container-security`.
- Generate an artifact-appropriate CycloneDX or SPDX SBOM where applicable, including runtime and OS dependencies; record source revision, resolved graphs and artifact digest. A Python requirements export alone is not the complete SBOM. Use provenance/attestations appropriate to distribution risk; publish only through authorized workflows.
- Maintain Semantic Versioning for published interfaces (or approved documented alternative), changelog, release notes, deployment/rollback or recovery instructions. Use `$release-readiness` for candidate disposition. Re-run affected gates when the candidate changes. Never deploy merely because tests pass.

## 14. Documentation and root cause analysis (PY-13; P12, P15)

README MUST document prerequisites, supported Python versions, environment setup, run/build/test commands, configuration, and troubleshooting. Public APIs MUST have usable docs. Synchronize architecture, contracts, `.env.example`, operational instructions and security docs in the same change as behavior. Record ADRs for significant decisions; proposed ADRs are not accepted decisions. Use `$adr-writer`, `$documentation-sync`, `$architecture-discovery`, and `$context-maintenance` as needed.

Significant defects, repeated CI failures, security incidents and operational outages require proportionate RCA. Record evidence, causal hypotheses, verified root cause, contributing factors, corrective/preventive actions, owner and verification criteria. Add regression checks and persist sanitized lessons. Use `$root-cause-analysis` or `$ci-failure-analysis`; do not claim a cause without evidence.

## 15. Spec Kit flow and constitutional gates

The parent constitution's gate definitions control. These are project procedures for applying them; Spec Kit does not automatically execute CI or every custom skill. Use the command form supported by the installed integration (Codex typically `$speckit-*`).

| Stage / gate | Required work product and exit evidence | Supporting skills |
|---|---|---|
| Specify / clarify — G01 | `spec.md`: identifiable requirements, measurable acceptance criteria, security/privacy impacts, performance objectives where material; clarify ambiguity | `spec-kit-validation` |
| Plan / tasks / analyze — G02 | `plan.md`: Technical Context, Constitution Check, standards version, applicability, concrete commands and thresholds; `research.md`, contracts, data model and quickstart as applicable; `tasks.md` with traceability, dependencies and gate tasks; resolve blocking analysis findings | `implementation-planning`, `threat-model`, `secure-design-review`, `adr-writer`, `spec-kit-validation` |
| Implement — G03 | Each task meets its own criteria; targeted tests, updated contracts and docs, security verification as applicable, recorded evidence | `test-generation`, `security-test-generation`, `context-maintenance` |
| Integration — G04 | Reviewed merge candidate, required full CI, audits for dependency changes, traceability and no unresolved blockers; approvals | `code-review`, `security-review`, `dependency-review`, `api-contract-review`, `migration-review`, `documentation-sync`, `spec-kit-validation` |
| Release — G05 | Identifiable candidate and artifact, fresh resolved-dependency audits, applicable security scans, SBOM, smoke/recovery checks and release approval | `supply-chain-review`, `container-security`, `release-readiness` |

### 15.1 Required plan additions

Add or reference the following in the active plan, without replacing Spec Kit's built-in sections. Values MUST be concrete or explicitly unresolved before G02 exit.

```markdown
## Python Engineering Standards Check
- Constitution version: [approved version]
- Engineering standards version: [approved version]
- Python/runtime/platform matrix: [actual versions and targets]
- Dependency manager and lockfiles: [paths, extras, build groups]
- Quality commands: [actual commands]
- Coverage: [overall target; security-critical paths and target]
- Security verification: [tools, versions, scope and disposition policy]
- Applicable conditional controls: [API, database, AI, container, etc.]
- Performance/reliability targets: [measurable values or N/A rationale]
- Integration and release gates: [jobs, evidence locations, approvals]

| Principle | Standard | Applicability / rationale | Verification | Status |
|---|---|---|---|---|
| P04 | PY-05 | Applicable | Full pytest suite and coverage | Pending |
| P07 | PY-07 | Applicable | Candidate lockfile audits | Pending |
```

The table is illustrative; evaluate all applicable P01–P15 and PY-01–PY-13. Record status as planned/pending until evidence exists. Do not report successful compliance merely because a task was created.

### 15.2 Task generation rules

- Each implementation task MUST identify affected requirement IDs, relevant constitutional/standards controls, expected files, dependencies, concrete acceptance criteria and validation. Add dedicated tasks for cross-cutting checks where necessary, not just generic "run tests" instructions.
- Plan an endpoint's contract verification/update as part of that endpoint task. Include separate final contract review. Include fresh candidate audit gates even when an earlier implementation task already audited dependencies.
- Distinguish task completion (G03), feature integration (G04) and release authorization (G05). If deployment is outside scope, keep the release gate pending/not executed; do not mark it PASS or silently waive it.

Example task entries (illustrative identifiers, adapt to the feature):

```markdown
- [ ] T021 [US1] Implement authorized resource endpoint in src/app/api/resources.py
  - Traceability: FR-004; P02/P04/P06; PY-05/PY-06/PY-08.
  - Acceptance: object-level authorization enforced; OpenAPI contract verified or
    updated in the same change; success, denied and cross-tenant tests pass.
  - Evidence: specs/<feature>/validation.md, T021 record.
- [ ] T036 Perform feature-level security and contract review; record findings,
  coverage and resolved-dependency audit evidence for this revision.
- [ ] T037 [G04] Re-audit all affected resolved lockfiles against the actual merge
  candidate when dependencies changed; verify mandatory CI/review checks.
- [ ] T038 [G05] On release authorization request, audit all resolved release
  graphs freshly against the actual release candidate; verify artifact identity,
  applicable security/recovery checks and approvals. Not satisfied by T036/T037.
```

For a new feature, use `$speckit-specify`, `$speckit-clarify` as needed, `$speckit-plan`, `$speckit-tasks`, `$speckit-analyze`, then `$speckit-implement` only after G02 is satisfied. Treat constitutional MUST violations as blocking; run custom `$spec-kit-validation` before integration. Optional Spec Kit commands may vary by installed version. Preserve Spec Kit's native artifact format and use supported template customization/presets if repeatable customization is required.

## 16. Validation evidence and acceptance

Store a sanitized index in `specs/<feature>/validation.md` referencing CI logs, reports or restricted artifacts. Record actual UTC timestamps, candidate revision (and working-tree diff identity for uncommitted local tests), tool version, command, scope, environment, exit status, result, finding IDs/disposition and reviewer where required. Use immutable artifact references/digests where available. Do not commit secrets or unredacted scanner output.

Allowed results: **PASS**, **FAIL**, **NOT RUN**, **BLOCKED**, **NOT APPLICABLE**. N/A requires evidence/rationale; FAIL, NOT RUN and BLOCKED cannot satisfy mandatory checks. If a permitted exception is approved, preserve the actual verification result and record the separate approved gate disposition rather than rewriting a failure as PASS.

```markdown
# Feature Validation

- Feature directory / branch:
- Candidate commit / diff digest / artifact digest:
- Constitution / standards versions:
- Environment and runtime:

| ID | Gate | Task / requirement | Principle / control | Command or review / scope | UTC time | Result | Evidence / finding / disposition |
|---|---|---|---|---|---|---|---|
| V001 | G04 | T037 | P04 / PY-05 | Full pytest + coverage | — | NOT RUN | — |
| V002 | G04 | T037 | P07 / PY-07 | Affected lockfiles audit | — | NOT RUN | — |
| V003 | G05 | T038 | P07/P14 / PY-07 | Fresh release graph audit | — | NOT RUN | — |

## Residual Risks and Exceptions
- Finding / affected requirement / owner / approval / expiration / compensating controls:

## Gate Disposition
- G03 implementation:
- G04 integration:
- G05 release:
- Required approvals:
- Blockers / next actions:
```

Definition of done: all applicable parent criteria and the current gate's Python checks satisfied, traceable evidence current, security findings dispositioned, contract/documentation changes synchronized, context updated and required approval obtained. Do not mark the release gate complete for an integration-only candidate.

## 17. Integration instructions (maintainer adoption)

1. Copy this file to `.specify/memory/engineering-standards.md` and inspect the existing constitution, standards, `AGENTS.md`, project tooling, templates and CI. Retain stricter approved requirements. Choose actual project settings (Python version, package manager, test matrix, security paths and risk policy).
2. Add an explicit reference to this file in the constitution's Project-Specific Standards section using the installed constitution workflow if an amendment is needed. Preserve its versioning and Sync Impact Report. Approve the profile and version it; the initial approved version can be 1.0.0.
3. Merge the following snippet into repository `AGENTS.md`. Confirm each referenced custom skill is installed; otherwise use the documented equivalent procedure and disclose the gap. Do not install unreviewed skills automatically.
4. Align the effective Spec Kit plan/task templates or supported preset with sections 15–16; verify the actual template resolution for the installed version. Do not edit upstream generated skill files merely to hardcode these conventions. Add deterministic scripts, CI jobs, branch rules and required review separately.
5. Run the read-only validation prompt below; address blockers, test real checks in a clean checkout and obtain maintainer approval. For an existing project, identify required remediation without silently relaxing mandatory requirements or marking pre-existing failures compliant.

### AGENTS.md integration snippet

```markdown
## Python Engineering Standards

- Before substantial work, read `.specify/memory/constitution.md` and
  `.specify/memory/engineering-standards.md`, the active feature artifacts,
  applicable ADRs and relevant `.context/` records.
- Apply approved Python control IDs PY-01–PY-13 and gates G01–G05.
  Record applicability, commands, thresholds and evidence in the feature plan,
  tasks and validation record. Never invent a passing result.
- Verify active Git branch, worktree and Spec Kit feature before edits.
  Preserve unrelated changes and do not merge or deploy without authorization.
- Use locked dependencies and documented project validation commands.
  Do not silently upgrade dependencies, weaken checks or modify approved scope.
- Use installed engineering skills for applicable review activities:
  $implementation-planning, $spec-kit-validation, $threat-model,
  $security-review, $code-review, $test-generation, $dependency-review,
  $api-contract-review, $documentation-sync, $context-maintenance,
  $release-readiness, and other conditional skills as documented in the standard.
- Record actual task/gate evidence in `specs/<feature>/validation.md`.
  Re-audit dependency changes at integration and all resolved graphs at release.
  Update session-owned handoffs and verified context without exposing secrets.
- If a required check cannot run, record BLOCKED/NOT RUN and do not claim
  completion. Only the authorized maintainer may approve permitted exceptions.
```

### Codex adoption assessment prompt (read-only)

```text
Use $spec-kit-validation to assess adoption of
.specify/memory/engineering-standards.md.

Read the current constitution, AGENTS.md, project metadata and lockfiles,
active feature artifacts, effective Spec Kit templates, CI and existing context.
Map each applicable P01–P15 principle, PY-01–PY-13 control and G01–G05 gate
to concrete requirements, tasks, commands, CI enforcement and evidence.
Identify conflicting or stricter existing obligations, unsupported Python
versions, dependency audit coverage gaps, missing coverage scopes, stale
contracts, unconfigured tools and missing approvals. Verify that each endpoint
updates/verifies its contract in the same change and that integration and
release audits require fresh candidate-specific evidence.

Return prioritized findings with file/line evidence, control IDs, required
remediation, proposed configuration, and blocking status. Distinguish policy
from actual implementation and enforcement. Do not change files, install tools,
run production operations, commit, or weaken any requirements.
```

## 18. Constitutional traceability index

| Principle | Python controls |
|---|---|
| P01 Specification-driven development | PY-01, PY-02; section 15 |
| P02 Security and privacy | PY-05, PY-06, PY-07, PY-10 |
| P03 Architecture | PY-01, PY-02, PY-04 |
| P04 Testing | PY-05 |
| P05 Code quality | PY-01, PY-03, PY-04, PY-05 |
| P06 Interfaces | PY-08 |
| P07 Supply chain | PY-03, PY-07, PY-12 |
| P08 Data | PY-06, PY-08 |
| P09 Reliability | PY-09 |
| P10 Performance | PY-04, PY-09 |
| P11 Change management | PY-02, PY-11 |
| P12 Documentation | PY-02, PY-11, PY-13 |
| P13 AI governance | PY-02, PY-06, PY-10, PY-11 |
| P14 Release integrity | PY-03, PY-07, PY-12 |
| P15 RCA and improvement | PY-13 |

## 19. Maintenance and references

Review this standard when the constitution, runtime support, toolchain, architecture, risk profile or release model changes. Use semantic versioning; record material changes, impact on existing specs/tasks/CI, approvals and remediation. Update linked templates and AGENTS.md references without rewriting historical evidence.

Official references for implementing and verifying the proposed defaults (consult the documentation for installed versions):

- [Spec Kit quickstart](https://github.github.com/spec-kit/quickstart.html) and [agentic SDD workflow](https://github.github.com/spec-kit/reference/agentic-sdd.html)
- [Spec Kit upgrade and template behavior](https://github.github.com/spec-kit/upgrade.html)
- [Python supported versions](https://devguide.python.org/versions/), [PEP 8](https://peps.python.org/pep-0008/), [Python packaging](https://packaging.python.org/)
- [uv CLI reference](https://docs.astral.sh/uv/reference/cli/) and [locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)
- [Ruff configuration](https://docs.astral.sh/ruff/configuration/), [mypy configuration](https://mypy.readthedocs.io/en/stable/config_file.html)
- [pytest](https://docs.pytest.org/), [pytest-cov](https://pytest-cov.readthedocs.io/), [coverage.py](https://coverage.readthedocs.io/en/latest/commands/cmd_reporting.html)
- [Bandit](https://bandit.readthedocs.io/en/latest/), [pip-audit](https://github.com/pypa/pip-audit), [Gitleaks](https://github.com/gitleaks/gitleaks)
- [OWASP ASVS](https://owasp.org/projects/ASVS), [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/), [OWASP GenAI Security Project](https://genai.owasp.org/)
- [OpenAPI specification](https://spec.openapis.org/oas/latest.html), [SQLAlchemy](https://docs.sqlalchemy.org/), [Alembic](https://alembic.sqlalchemy.org/)
- [CycloneDX](https://cyclonedx.org/), [SPDX](https://spdx.dev/)

**Adoption status:** Proposed reusable profile; not yet ratified, configured or enforced in a specific repository. Reference command examples require the selected tools and paths, authorized network access where needed, and local CI validation. No application tests or security scans have been performed by creation of this document.
