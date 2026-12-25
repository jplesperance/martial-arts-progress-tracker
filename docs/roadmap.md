# Application Feature Roadmap

Status: Approved first-release roadmap | Owner: TBD | Last reviewed: 2026-12-23 (R001 corrective integration)
Inception evidence base: `a4071ab612307f135fc0a26593857686219219bd`. R001 integration evidence base: protected `main` at `862aba19f0489071a06f84890d889cae32890efb`.

## Product and architecture references

- [Vision](product-vision.md)
- [Requirements](requirements.md)
- [Architecture and foundational ADRs](architecture.md#decisions-and-uncertainties)
- [Domain model](domain-model.md)
- [Threat model](security/threat-model.md)
- [Development workflow](development-workflow.md)

The product scope and first-release outcomes were confirmed during inception. The
individual requirement rows remain Draft. The maintainer explicitly approved the
R001–R012 feature scopes, priorities and hard dependencies on 2026-12-16. All features are P0
because they deliver required first-release capabilities or necessary foundations.
The dependency graph controls sequencing. Each feature must pass its applicable gates.
R001 is Integrated at `862aba19f0489071a06f84890d889cae32890efb` on protected `main`. G03, initial G04 and corrective G04 passed, the maintainer authorized PR #1 and PR #2 integration, and the integrated tree matches the reviewed corrective candidate. G05 remains pending for the separately authorized release milestone. The R001 prerequisite for R002 is satisfied; R002 still requires its own readiness and design gates. See the [R001 validation record](../specs/001-secure-application-foundation/validation.md).

## Feature Registry

| ID | Feature | Priority | Dependencies | Status | Spec Directory | Integration Revision |
| --- | --- | --- | --- | --- | --- | --- |
| R001 | Secure application foundation | P0 | — | Integrated | [specs/001-secure-application-foundation](../specs/001-secure-application-foundation/spec.md) | `862aba19f0489071a06f84890d889cae32890efb` |
| R002 | Local accounts and authorization foundation | P0 | R001 | Implementing | [specs/002-local-accounts-authorization](../specs/002-local-accounts-authorization/spec.md) | — |
| R003 | Style curricula and membership | P0 | R002 | Approved | — | — |
| R004 | Configurable progression standards and revisions | P0 | R003 | Approved | — | — |
| R005 | Reusable templates and weekly practice planning | P0 | R003 | Approved | — | — |
| R006 | Practice logging and repetition history | P0 | R005 | Approved | — | — |
| R007 | Form competency and current-period counts | P0 | R004, R006 | Approved | — | — |
| R008 | Weekly video assessment and grading | P0 | R004, R006 | Approved | — | — |
| R009 | Style-rank readiness, confirmation and evidence retention | P0 | R007, R008 | Approved | — | — |
| R010 | Dated Markdown exports for Obsidian | P0 | R009 | Approved | — | — |
| R011 | USB backup and controlled storage restore | P0 | R004, R006 | Approved | — | — |
| R012 | Restricted historical promotion reconstruction | P0 | R009, R011 | Approved | — | — |

Use immutable R001-style IDs; IDs are independent of Spec Kit branch numbers. Priority:
P0, P1, P2, P3. The dependency column contains hard prerequisite capabilities only.
Use `—` for unset spec directories or integration revisions. See the development
workflow for status transitions. Independent features require an approved integration
base. Integration evidence, rather than a planned dependency, establishes prerequisite
completion.

## Requirements-to-feature mapping

These IDs refer to the canonical [application requirements](requirements.md#requirements-registry).
The primary feature coordinates verification of the overall requirement with the
contributing features. Initial capability checks belong to the respective feature;
end-to-end first-release conditions are verified on the integrated candidate.

| Requirement | Primary feature | Contributing features | Coverage / shared responsibility |
| --- | --- | --- | --- |
| APP-FR-001 | R003 | — | Primary feature delivers the requirement. |
| APP-FR-002 | R005 | — | Primary feature delivers the requirement. |
| APP-FR-003 | R006 | R007 | Primary feature delivers the requirement. |
| APP-FR-004 | R009 | R004, R007, R008 | Form criteria and completion in R004/R007, gate evidence in R008; combine at R009. |
| APP-FR-005 | R002 | — | Primary feature delivers the requirement. |
| APP-FR-006 | R003 | R004 | Primary feature delivers the requirement. |
| APP-FR-007 | R010 | R006, R009 | R006 logs both activities; R009 makes promotion note; R010 exports it. |
| APP-FR-008 | R008 | — | Primary feature delivers the requirement. |
| APP-FR-009 | R007 | R003, R004, R006 | R003 categories, R004 minimums, R006 logs, R007 verifies current-period criteria. |
| APP-FR-010 | R008 | — | Primary feature delivers the requirement. |
| APP-FR-011 | R009 | R004, R007 | R004 rank mapping and R007 form competency feed R009 style advancement. |
| APP-FR-012 | R009 | R004, R007, R008 | R004 revisions, R007 recalculation and R008 superseded assessment evidence feed R009. |
| APP-FR-013 | R001 | R003, R006 | R001 fresh-start baseline; R003/R006 extend empty-state verification; final candidate retest. |
| APP-FR-014 | R009 | R007 | R007 form view; R009 style/form dashboard freshness after saved practice. |
| APP-FR-015 | R012 | — | Primary feature delivers the requirement. |
| APP-NFR-001 | R001 | — | R001 establishes deployment; full candidate home-network walkthrough at release. |
| APP-NFR-002 | R001 | R002, R006, R008, R010 | R001 local operation baseline; R002/R006/R008/R010 app-local tests and full outage walkthrough at release. |
| APP-NFR-003 | R006 | R008 | R006 timed data entry; R008 actionable weekly review and final walkthrough. |
| APP-NFR-004 | R011 | — | R011 storage backup/restore; full candidate restore with later schema at release. |
| APP-NFR-005 | R001 | R011 | R001 package/persistence baseline; R011 storage recovery; retest candidate replacement. |
| APP-NFR-006 | R011 | R012 | R011 backup outcome and usable restore; R012 reconstructs historical promotion. |
| APP-SEC-001 | R008 | R002 | R002 reusable authorization boundary; R008 grading and negative tests. |
| APP-SEC-002 | R008 | R002, R003 | R002/R003 scoped access foundation; R008 assessment and private video ACL verification. |
| APP-SEC-003 | R009 | R002, R007, R012 | R002 permission boundary, R007 form policy if applicable, R009 style-rank confirmation, R012 restricted historical recovery. |
| APP-SEC-004 | R002 | R003, R004, R005, R011, R012 | R002 local credential and server role policy; every affected feature enforces its own permissions. |
| APP-SEC-005 | R010 | — | Primary feature delivers the requirement. |
| APP-SEC-006 | R009 | R011, R012 | R009 atomic evidence cleanup; R011 verified replacement backup and R012 restore reconciliation. |
| APP-SEC-007 | R009 | — | R009 acknowledgment and atomic cleanup. |

## Feature Definitions

The listed controls reference the [threat register](security/threat-model.md#threat-register-stride-and-abuse-cases)
and its proposed controls/verification. Mandatory constitutional obligations apply to
every affected feature even when listed once as foundation work. These are feature-level
scope and acceptance outcomes rather than implementation tasks.

### R001 — Secure application foundation

- **Objective and user value.** Establish an installable, locally reachable empty application and the shared engineering baseline for subsequent features.
- **Scope and non-goals.** React/Python application shell, documented API boundary, SQLite persistence and migrations, Docker packaging, reproducible build and applicable CI/security checks. Excludes curriculum and practice functionality.
- **Application requirement IDs.** APP-NFR-001, APP-NFR-002, APP-NFR-005, APP-FR-013.
- **Capabilities delivered.** A clean, versioned deployment with persistent app-owned storage and a repeatable verification environment.
- **Hard dependencies and rationale.** None. Constitution and accepted foundation decisions constrain the design.
- **Shared interfaces, data and security impacts.** ADR-001/002/005; LAN-only HTTPS and host/container boundaries, offline assets, active server storage protection against removed-disk access with authorized local unlock, least-privilege runtime, lockfiles and candidate audit evidence.
- **Threats to address.** TH-001, TH-008, TH-018 (active server disk), TH-022, TH-023, TH-024, TH-025, TH-026, TH-027 in the applicable feature scope. R011 retains responsibility for the USB backup and recovery boundary under TH-018.
- **Acceptance outcomes.** An identifiable first-release foundation candidate runs in an authorized Ubuntu Docker test environment. The ready browser shell is usable within five seconds of fresh navigation with and without internet access. Controlled synthetic persistence survives container replacement, remains protected from removed-disk access, and is accessible after authorized offline local unlocking following a server reboot. A fresh app has no curriculum or practice data. See the feature specification for complete acceptance scenarios.
- **Open decisions and coordination.** OQ-02/03/05; TM-D01/05/07/08. Resolve framework/runtime and deployment choices, applicable approved engineering controls, Spec Kit gate alignment, and CI enforcement. Release authorization remains separate.
- **Spec directory and evidence.** [Approved specification](../specs/001-secure-application-foundation/spec.md), [requirements quality checklist](../specs/001-secure-application-foundation/checklists/requirements.md), [approved plan](../specs/001-secure-application-foundation/plan.md) and [validation index](../specs/001-secure-application-foundation/validation.md) on `feature/001-secure-application-foundation`. Phase 0 research and Phase 1 design artifacts complete. G02 and IMPLEMENT preflight approved on 2026-12-18; T001 complete. Implementation started 2026-12-18; T001–T044 complete and G03 passed 2026-12-22 UTC on source `72cf8bfb8133e5c61ca8b0ee8e14cc4d7c8ad335`, with both independently built candidates, actual isolated acceptance and reviewed current dependency, tool, security and contract evidence. T045–T047 completed with approved PR #1 and corrective PR #2 integration (V086–V087, V091). T048 remains pending successful foundation-only G05; the ADR-018 ordering correction requires fresh G04 and G05. R002 prerequisite integration is satisfied, with its own readiness and design gates still required.

### R002 — Local accounts and authorization foundation

- **Objective and user value.** Give the practitioner separate instructor and student sign-in and establish the trusted permissions boundary.
- **Scope and non-goals.** Operator-controlled account provisioning, local password/session lifecycle, role enforcement, deny-by-default authorization and reusable style-scope policy interface. Style-specific records and membership assignment are part of R003.
- **Application requirement IDs.** APP-FR-005, APP-SEC-004, APP-SEC-001, APP-SEC-002, APP-SEC-003, APP-NFR-002.
- **Capabilities delivered.** Two independently authenticated local role contexts and a backend authorization contract for later endpoints.
- **Hard dependencies and rationale.** R001 supplies local deployment, protected persistence and API foundations.
- **Shared interfaces, data and security impacts.** ADR-002; tests for invalid credentials, revoked sessions, CSRF, direct role escalation and operator-only account administration.
- **Threats to address.** TH-001, TH-002, TH-003, TH-004, TH-005, TH-006, TH-013, TH-024, TH-025, TH-027 in the applicable feature scope.
- **Acceptance outcomes.** Provision and sign in with separate student/instructor accounts from the home-network test client while external internet is unavailable. Invalid credentials and a student attempting an instructor-only protected operation are denied. Logout/expiry invalidates the session.
- **Open decisions and coordination.** OQ-03; TM-D01/02/07. Set provisioning/reset, session and credential policy, access matrix and protected security-event scope. Reassess the R001-only [ASVS V11.3.3 and V16.4.3 dispositions](../specs/001-secure-application-foundation/validation.md#approved-r001-asvs-target-gap-dispositions) at R002 G02 before account data or authenticated activity, including authenticated-storage feasibility and logging separation/detection/escalation. Style object tests are added when those resources exist.
- **Spec directory and evidence.** [Approved R002 specification](../specs/002-local-accounts-authorization/spec.md), [requirements quality checklist](../specs/002-local-accounts-authorization/checklists/requirements.md) and [validation](../specs/002-local-accounts-authorization/validation.md). Selection readiness for SPECIFY confirmed against actual protected `main` integration `5c17fcbb753c435015ae419074b9fe6d193bbfc6` (PR #3). R002 specification was clarified and G01 was approved by the maintainer on 2026-12-24 UTC (V008). Phase 0/1 planning is complete on `feature/002-local-accounts-authorization`, with [plan](../specs/002-local-accounts-authorization/plan.md), research, data model, contracts, quickstart and security review. Task generation and analysis are complete. The maintainer approved G02 and IMPLEMENT readiness is recorded in [V013](../specs/002-local-accounts-authorization/validation.md#final-g02-and-implement-readiness). R002 is implementing on the approved feature branch. Packaged acceptance and G03 remain pending.

### R003 — Style curricula and membership

- **Objective and user value.** Let authorized instructors create fresh style curricula and establish student/instructor membership within each style.
- **Scope and non-goals.** Styles, membership/ownership, forms, sections, drills, and available refinement categories. Level-specific requirements and progression-rule revisions are delivered by R004. No imported curricula.
- **Application requirement IDs.** APP-FR-001, APP-FR-006, APP-FR-009, APP-FR-013, APP-SEC-004, APP-SEC-002.
- **Capabilities delivered.** Stable style and activity identities; authorized curricula and student enrollment context for planning, logging and standards.
- **Hard dependencies and rationale.** R002 supplies authenticated identities, privilege policy and operator bootstrap. Bind style ownership/membership here to avoid a circular identity/curriculum dependency.
- **Shared interfaces, data and security impacts.** Object-level scopes, deny cross-style writes/reads, validation of names and reference identities, protected membership changes.
- **Threats to address.** TH-004, TH-005, TH-006, TH-007, TH-008, TH-025 in the applicable feature scope.
- **Acceptance outcomes.** Create Wing Chun and an independently configured second sample style from an empty starting state, with forms, sections, drills and refinement categories. Authorized accounts can access their scoped curriculum; a synthetic unrelated instructor and student attempting curriculum edits are denied.
- **Open decisions and coordination.** OQ-01/03; TM-D02/05. Decide style creation/assignment workflow, student curriculum visibility and multiple-instructor edit race semantics. Full second-style rubric completes later.
- **Spec directory and evidence.** Pending feature selection, specification and execution.

### R004 — Configurable progression standards and revisions

- **Objective and user value.** Let style instructors define configurable form levels, rank mappings and gate criteria while preserving prior versions.
- **Scope and non-goals.** Form-level full-form and section/refinement minimums, style-rank definitions and ordered mappings, gate definitions and rule versions. Establish each student's initial rank/target and stable references using configured starting states. No counting, grading or promotion yet.
- **Application requirement IDs.** APP-FR-004, APP-FR-006, APP-FR-009, APP-FR-011, APP-FR-012, APP-SEC-004.
- **Capabilities delivered.** Versioned current progression standards and shared rank/gate identity contract used independently by form competency and weekly assessments.
- **Hard dependencies and rationale.** R003 supplies scoped style, form, section and refinement identities and membership.
- **Shared interfaces, data and security impacts.** ADR-003; validate criterion values and references, restrict rule changes to authorized instructors, protect immutable historical revisions. Agree revision semantics with R007–009.
- **Threats to address.** TH-004, TH-005, TH-006, TH-008, TH-010, TH-025, TH-026 in the applicable feature scope.
- **Acceptance outcomes.** Configure the SLT Level 1 fixture (15 full-form reps and three per section, including one qualifying refinement from the allowed categories) and a style rank with its required forms and explicit gates. Edit one rule; new readers see the current revision and can still resolve the original definition. Unrelated instructor cannot edit.
- **Open decisions and coordination.** OQ-01/02; TM-D02/03. Resolve rank/level mapping, starting rank, gate revision semantics and full rubrics. Exercise the effect of changed criteria on progress in R007–009.
- **Spec directory and evidence.** Pending feature selection, specification and execution.

### R005 — Reusable templates and weekly practice planning

- **Objective and user value.** Plan the upcoming week ahead of practice using editable daily templates.
- **Scope and non-goals.** Style-scoped reusable template, ordered/timed activities, technical focus and independent dated session plans. Typical five-day week; no automatic suggestions or mixed-style sessions.
- **Application requirement IDs.** APP-FR-002, APP-SEC-004.
- **Capabilities delivered.** Saved independently editable single-style plans available to the student and later consumed by the log workflow.
- **Hard dependencies and rationale.** R003 supplies curricula, membership and stable referenced activity IDs.
- **Shared interfaces, data and security impacts.** Template versus session ownership, scoped activity lookup, duration validation and safe notes. Coordinate template/activity contracts with R006.
- **Threats to address.** TH-004, TH-006, TH-007, TH-008, TH-022, TH-027 in the applicable feature scope.
- **Acceptance outcomes.** Create a template and five dated practice plans; edit one activity/time/focus in one session and confirm the reusable template and other sessions remain intact. Reject activity references to another style.
- **Open decisions and coordination.** OQ-02/03; TM-D02/07. Decide template maintenance role and handling of curriculum edits to historical plans.
- **Spec directory and evidence.** Pending feature selection, specification and execution.

### R006 — Practice logging and repetition history

- **Objective and user value.** Record what actually happened in a practice and immediately see its saved practice volume.
- **Scope and non-goals.** Written log paired with its independent plan, completed activities, full-form/section/drill counts, section refinement focus and technical observations. Readable logged history and immediate raw practice totals. Level-relative counting and Markdown download are delivered by R007 and R010.
- **Application requirement IDs.** APP-FR-003, APP-FR-007, APP-FR-009, APP-FR-013, APP-NFR-003, APP-NFR-002.
- **Capabilities delivered.** Authoritative saved practice history, stable event/identity and date contract for later progression and grading.
- **Hard dependencies and rationale.** R005 supplies the planned session and referenced activities; its dependencies provide membership and identity.
- **Shared interfaces, data and security impacts.** Validate repetitions and style scope, preserve planned record, prevent duplicate submission and protect record ownership. Agree event-time and correction handling with R007.
- **Threats to address.** TH-004, TH-005, TH-007, TH-008, TH-009, TH-022, TH-027 in the applicable feature scope.
- **Acceptance outcomes.** Save a session that differs from its plan, including whole-form repetitions, section repetitions with a focus, and drills. Reload and verify planned/actual details and raw totals update without waiting for grading. Repeat a save without double-counting. Time a representative one-hour log entry within ten minutes.
- **Open decisions and coordination.** OQ-02/03/04; TM-D02/03/05/07. Resolve edit, backdating and duplicate/correction rules before affected implementation. Meaningful weekly refinement walkthrough completes in R008/R009.
- **Spec directory and evidence.** Pending feature selection, specification and execution.

### R007 — Form competency and current-period counts

- **Objective and user value.** Show and advance competency independently for each form according to the current configured repetition criteria.
- **Scope and non-goals.** Server-derived per-period full-form, section and qualifying focus counts, eligibility, form advancement boundaries and form-progress view. Style-rank assessment and promotion remain in R008/R009.
- **Application requirement IDs.** APP-FR-003, APP-FR-004, APP-FR-009, APP-FR-011, APP-FR-012, APP-FR-014, APP-SEC-003.
- **Capabilities delivered.** Accurate form competency and current-period progress contract for the style readiness calculation.
- **Hard dependencies and rationale.** R004 supplies current/revised form criteria; R006 supplies dated practice history and event identities.
- **Shared interfaces, data and security impacts.** ADR-003; prevent replay, cross-form credit, historical rewriting and stale eligibility. Confirm authorization for form-level changes before exposing promotion operation.
- **Threats to address.** TH-004, TH-005, TH-008, TH-009, TH-010, TH-011, TH-025 in the applicable feature scope.
- **Acceptance outcomes.** With the SLT fixture, insufficient full forms or missing qualifying refinement prevents eligibility. Meeting all required minimums establishes eligibility; authorized advancement resets only that form's period while another form and earlier logs retain their counts. Current revisions and accepted practice corrections recalculate the form view.
- **Open decisions and coordination.** OQ-01/02; TM-D03. Explicit instructor confirmation for form-level advancement is still a proposed product choice in ADR-003. Confirm period boundary/timezone, backdating and correction policy.
- **Spec directory and evidence.** Pending feature selection, specification and execution.

### R008 — Weekly video assessment and grading

- **Objective and user value.** Let a student submit a weekly private video reference and let the appropriate instructor review practice and grade current gates.
- **Scope and non-goals.** Target style rank and current gate revision, video URL reference and browser handoff, relevant practice logs/count history, 1–5 scores, explicit per-gate met decision, drafts and finalization after review, superseded assessment history. No uploading/hosting or style-rank change.
- **Application requirement IDs.** APP-FR-008, APP-FR-010, APP-FR-012, APP-FR-004, APP-NFR-002, APP-NFR-003, APP-SEC-001, APP-SEC-002.
- **Capabilities delivered.** An authorized, finalized assessment bound to the current gate definition and reviewed reference, plus historical draft/superseded evidence for R009.
- **Hard dependencies and rationale.** R004 supplies target rank/gate revisions and starting state; R006 supplies actual practice records for instructor review. Form competency can be developed independently; the assessment records gate evidence rather than evaluating rank eligibility.
- **Shared interfaces, data and security impacts.** ADR-002/003; style/student read and grade permissions, approved private YouTube reference validation, no server video fetch, freshness on changed link/gate, draft isolation.
- **Threats to address.** TH-004, TH-006, TH-007, TH-008, TH-010, TH-015, TH-016, TH-025, TH-027 in the applicable feature scope.
- **Acceptance outcomes.** Save a draft without video review and verify it cannot be a qualifying finalized assessment. Open a private test video as intended viewer, review a student's authorized practice records, record 1–5 scores and explicit gate decisions, and finalize. Reject out-of-range score and unrelated instructor; change a gate and preserve the superseded assessment while requiring new evidence. From logs and assessment, identify one specific refinement to prioritize.
- **Open decisions and coordination.** OQ-01/03; TM-D02/03/05/07. Decide draft visibility, exact weekly-assessment rules and when video/grade changes require fresh review. External viewer test uses authorized synthetic evidence.
- **Spec directory and evidence.** Pending feature selection, specification and execution.

### R009 — Style-rank readiness, confirmation and evidence retention

- **Objective and user value.** Combine form qualifications and a current finalized weekly assessment into style-rank readiness and an instructor-confirmed promotion.
- **Scope and non-goals.** Backend style-readiness calculation, dashboard's current form and style progress projections after logging, promotion preview/acknowledgment, confirmation, retained evidence, completed-level cleanup and promotion note. First-release reversal and recovery-specific rank writes excluded.
- **Application requirement IDs.** APP-FR-004, APP-FR-011, APP-FR-012, APP-FR-014, APP-FR-007, APP-SEC-003, APP-SEC-006, APP-SEC-007.
- **Capabilities delivered.** A committed style promotion and retained provenance that R010 exports and R012 may reconstruct in a restricted recovery scenario.
- **Hard dependencies and rationale.** R007 supplies accurate form competency; R008 supplies current finalized gate evidence. Keep confirmation, rank change and cleanup in the same feature to preserve atomicity.
- **Shared interfaces, data and security impacts.** ADR-003/004; permission and current eligibility recheck, stale acknowledgment protection, atomic rank/evidence/cleanup, explicit preservation of final and gate-change-superseded scores. Coordinate backup retention with R011.
- **Threats to address.** TH-004, TH-005, TH-006, TH-008, TH-010, TH-011, TH-021, TH-025 in the applicable feature scope.
- **Acceptance outcomes.** With required form levels met, prevent advancement if gates are incomplete, spread across assessments, draft or stale. Show Ready to advance only on full current eligibility. Saving a practice log updates both form and style readiness views. Cancel or attempt acknowledgment-free/stale confirmation and verify nothing changes. Confirm as an authorized instructor and verify exactly one promotion, its note, correct retained scores/decisions, all completed-level video links removed, and unrelated records preserved.
- **Open decisions and coordination.** OQ-01/02/03; TM-D03/05/07. Define preview invalidation, concurrency, transaction and retention scope. Perform full two-style promotion acceptance in the integrated release candidate.
- **Spec directory and evidence.** Pending feature selection, specification and execution.

### R010 — Dated Markdown exports for Obsidian

- **Objective and user value.** Download a usable, privacy-scoped practice log for manual placement in Obsidian.
- **Scope and non-goals.** Dated Markdown download of planned and actual practice and confirmed promotion note when applicable, filename/layout and authorized content projection. No vault integration or weekly assessment details.
- **Application requirement IDs.** APP-FR-007, APP-SEC-005, APP-NFR-002.
- **Capabilities delivered.** Complete documented Markdown handoff, including promotion-note export before operational recovery acceptance.
- **Hard dependencies and rationale.** R009 supplies the committed promotion note and its dependencies supply practice logs. Linking the completed workflow here avoids premature partial export semantics.
- **Shared interfaces, data and security impacts.** APP-SEC-005; owner-scoped export, safe filenames and content rendering, explicit exclusion of scores/private references from assessment fields and approved free-text privacy handling.
- **Threats to address.** TH-004, TH-007, TH-017, TH-021, TH-027 in the applicable feature scope.
- **Acceptance outcomes.** Download a dated log with actual deviations and open it in Obsidian. A subsequent export after confirmed advancement includes the appropriate promotion note; synthetic restricted score/link fields are absent, and other students cannot request the file.
- **Open decisions and coordination.** OQ-03/04; TM-D02/05. Confirm layout, which log receives promotion note, duplicate filename behavior and handling of private content deliberately pasted into the written log.
- **Spec directory and evidence.** Pending feature selection, specification and execution.

### R011 — USB backup and controlled storage restore

- **Objective and user value.** Provide an operator-invoked Ubuntu backup/restore command that protects the last usable recovery copy.
- **Scope and non-goals.** Persistent SQLite snapshot/restore process and schema compatibility, USB destination identity, staged verification and replacement, sanitized backup logs, cron-compatible command and restore permission/account-session reconciliation foundations. Historical promotion reconstruction delivered by R012.
- **Application requirement IDs.** APP-NFR-004, APP-NFR-005, APP-NFR-006, APP-SEC-006, APP-SEC-004.
- **Capabilities delivered.** Verified backup/restore capability on actual persistent app records, with a protected operator-controlled recovery boundary for R012.
- **Hard dependencies and rationale.** R004 supplies versioned curriculum/rank records and R006 supplies real persisted practice records, with accounts/memberships inherited. Promotion is independently testable; final backup retention is exercised jointly at R009/R012/release.
- **Shared interfaces, data and security impacts.** ADR-005/002/004; protected storage/backup provenance, verify before replacement, retain previous valid copy on failure, invalidate restored sessions and reconcile membership before normal access; no ordinary rank override.
- **Threats to address.** TH-013, TH-014, TH-018, TH-019, TH-020, TH-021, TH-022, TH-024, TH-025, TH-026 in the applicable feature scope.
- **Acceptance outcomes.** Run the backup command against an external USB test destination and restore a compatible empty app from the verified backup; accounts, curricula, standards and logs survive the test. Missing/full USB or interrupted/invalid backup leaves previous copy intact and logs the outcome. Verify the last-success age against the seven-day target. The final integrated candidate additionally verifies removed promotion evidence is absent from replacement backups.
- **Open decisions and coordination.** OQ-02/03/04; TM-D01/04–07. Choose encryption/key recovery, backup format/provenance, mount/storage, cron/log review cadence and authorized restore process. Conduct test with synthetic records. Coordinate schema changes with R007/R008; retest after later migrations.
- **Spec directory and evidence.** Pending feature selection, specification and execution.

### R012 — Restricted historical promotion reconstruction

- **Objective and user value.** Recover previously attained style rank and promotion note after restoring an older backup, while recording any missing qualification evidence.
- **Scope and non-goals.** Operator-authorized, restore-bound and closed recovery context; scoped instructor reconstruction from available historical records, recovered provenance and qualification-evidence gap, ordinary eligibility isolation and applicable retention reconciliation. Excludes routine manual rank override and normal promotion reversal.
- **Application requirement IDs.** APP-FR-015, APP-NFR-006, APP-SEC-003, APP-SEC-006, APP-SEC-004.
- **Capabilities delivered.** Recoverable first-release progression history under the approved exception, with verifiable rank/evidence provenance and normal workflow integrity.
- **Hard dependencies and rationale.** R009 supplies committed promotion records and their semantics; R011 supplies verified restore and its restricted operator boundary. R010's Markdown note is one source of available records, with export/recovery compatibility verified jointly at release.
- **Shared interfaces, data and security impacts.** ADR-004/005; TH-012 critical recovery bypass, role/style restrictions, restore identity, expiry/closure, replay prevention and explicit missing evidence. Retention is applied to known recovered completed levels.
- **Threats to address.** TH-004, TH-005, TH-012, TH-013, TH-014, TH-021, TH-025 in the applicable feature scope.
- **Acceptance outcomes.** Restore an earlier backup predating a known promotion, reconstruct the known rank/note as a permitted instructor and record missing scores/gates explicitly. Reject reconstruction outside the authorized restore context, by an unrelated account, or repeated. Confirm ordinary advancement still requires current qualification and replacement backup omits removed evidence.
- **Open decisions and coordination.** OQ-03/04; TM-D04/05/06/07. Approve activation/closure, scope and permitted history, audit/provenance, reconciliation of post-restore permissions/retention and incomplete records.
- **Spec directory and evidence.** Pending feature selection, specification and execution.


## Development Waves

| Wave | Roadmap IDs | Entry criteria | Exit criteria | Shared resource conflicts |
| --- | --- | --- | --- | --- |
| 1 — Secure foundation | R001 → R002 → R003 | Roadmap approval recorded; resolve applicable governance, topology and identity/ingress choices. | Installable empty application, local role accounts, fresh style curricula and membership integrated. | Shared API conventions, identity and persistence schema. Execute prerequisites in sequence. |
| 2 — Standards and planning | R004, R005 | R003 integrated; agree style/activity identities, API and migration ownership. | Configurable versioned standards and independent weekly plans integrated. | Shared curriculum IDs and SQLite migrations. Isolated worktrees and serialized integration if developed concurrently. |
| 3 — Practice history | R006 | R005 integrated; agree log and practice-event contract. | Planned/actual practice, counts and refinement records integrated. | Log schema and period attribution contract needed by R007/R008/R011. R004 is required for the next wave, not a hard dependency of basic logging. |
| 4 — Competency, assessment and restore | R007, R008, R011 | R004 and R006 integrated; approve remaining progression/assessment/storage decisions. | Independent form competency, finalized gate evidence and verified backup/restore foundation integrated. | Shared SQLite migrations, access rules, rank target interface and restore schema; coordinate and revalidate affected contracts. |
| 5 — Style advancement | R009 | R007 and R008 integrated; resolve atomic promotion and evidence retention decisions. | Correct style readiness and confirmed promotion workflow integrated. | R009 owns promotion transaction and cleanup. Coordinate with R011 backup checks. |
| 6 — Export and recovery completion | R010, R012 | R009 integrated for both. R012 also requires R011 and approved recovery controls; R010 requires export policy. | Privacy-scoped export and authorized reconstruction with explicit evidence gaps and verified negative tests integrated. | R010 reads committed promotion notes. R012 writes recovered records under the agreed permission and recovery contracts. Revalidate export and backup compatibility jointly. |
| Release milestone | R001–R012 | All required features integrated with applicable G04 evidence; actual release candidate identified. | Two complete style promotions, feedback dashboard, logging target, private viewer/export boundaries, local outage operation, container replacement, USB backup and restore/reconstruction acceptance plus applicable G05 evidence and explicit release authorization. | Run integrated checks against the same candidate; fresh dependency audits and artifact/security/recovery evidence. Release is a gate, not a feature. |

These waves sequence hard prerequisites while keeping independent work possible only after
its shared interfaces are defined. Use isolated worktrees for authorized concurrent feature
development, coordinate shared schema revisions, and revalidate downstream changes after
integration. Verify prerequisites in the integration branch. The Approved features
advance individually to Ready when the feature-readiness assessment verifies their
selection prerequisites.

### Hard dependency graph

```mermaid
flowchart TD
    R001["R001 Secure application foundation"]
    R002["R002 Local accounts and authorization foundation"]
    R003["R003 Style curricula and membership"]
    R004["R004 Configurable progression standards and revisions"]
    R005["R005 Reusable templates and weekly practice planning"]
    R006["R006 Practice logging and repetition history"]
    R007["R007 Form competency and current-period counts"]
    R008["R008 Weekly video assessment and grading"]
    R009["R009 Style-rank readiness, confirmation and evidence retention"]
    R010["R010 Dated Markdown exports for Obsidian"]
    R011["R011 USB backup and controlled storage restore"]
    R012["R012 Restricted historical promotion reconstruction"]
    R001 --> R002
    R002 --> R003
    R003 --> R004
    R003 --> R005
    R005 --> R006
    R004 --> R007
    R006 --> R007
    R004 --> R008
    R006 --> R008
    R007 --> R009
    R008 --> R009
    R009 --> R010
    R004 --> R011
    R006 --> R011
    R009 --> R012
    R011 --> R012
```

## Cross-feature decisions and scope boundaries

- **Governance and first foundation.** The constitution is ratified. The Python engineering
  profile is proposed; OQ-05 and TM-D08 require applicable approved engineering controls,
  effective G02 workflow/tasks synchronization and candidate CI/audit procedures before
  affected implementation. Current ADR status headings record approval, while remaining-work
  statements and architecture index still describe pending decisions. Reconcile the scope of
  those approvals as part of planning.
- **Shared contracts.** Style/activity/enrollment IDs from R003, versioned rank/gate
  references from R004, practice-event and date semantics from R006, form-state read contract
  from R007, and finalized assessment/revision evidence from R008 are prerequisites to
  R009. Version these contracts and synchronize each endpoint contract in the same change
  as the endpoint. No task or endpoint design is finalized by this roadmap.
- **Open product data.** OQ-01's reference second style, Wing Chun and second-style
  rank mappings, full gate rubrics, and form-level advancement confirmation are planning
  inputs. Approval of form confirmation, correction/backdating, video re-review rules and
  assessment timing is needed before the affected feature.
- **Security and operations.** OQ-02–04 and TM-D01–07 remain open by affected slice.
  Particularly sensitive boundaries are promotion atomicity, private video access,
  storage sanitization and the restore-only promotion reconstruction. Threat IDs and
  controls are linked above; threat review, design approvals and verification remain pending.
- **Future directions outside first-release delivery.** AI-assisted recommendations and
  principle coverage, mixed-style practice, Android, public deployment, video hosting,
  historical import and normal promotion reversal remain outside the first-release scope.
  Confirm future requirements and review newly introduced trust boundaries before
  adding them to the feature registry.

## Decomposition evidence

| Reference / control | Result | Limitation / next owner |
|---|---|---|
| APP-FR-001–015, APP-NFR-001–006, APP-SEC-001–007 | All 28 requirement rows mapped to one primary feature and relevant contributors | Requirements registry remains Draft; maintainer approval required |
| TH-001–027, security requirements and TM-D01–08 | All 27 threats allocated to relevant feature slices | Target risks and implementation checks pending; security review by affected feature |
| Approved R001–R012 hard dependencies | Acyclic; separate curriculum, rules, practice, form progress, assessment, promotion and recovery boundaries | Architecture decisions and shared contracts must be verified during G02 |
| Static validation | Read-only Python structural check returned 0 for registry IDs/statuses, 28 bidirectional requirement mappings, threat coverage, dependency ordering, diagram edges and relative file links. `git diff --check` returned 0. | Mermaid rendering and implementation tests remain pending |
| First-release acceptance scenarios | Allocated across feature outcomes plus integrated release milestone | No application candidate or acceptance execution evidence |
| Working tree | Evidence revision above inspected on `main`; R001 selected on `feature/001-secure-application-foundation`, approved spec committed at `ab9b6cd` | R001 is Planning. R002–R012 remain Approved. No integration revisions recorded. |

## Change History

| Date | IDs | Change | Rationale / approval |
|---|---|---|---|
| 2026-12-16 | R001–R012 | Initial proposed decomposition, primary requirement mappings, hard prerequisites and development waves | Maintainer review pending; based on confirmed first-release inception scope, ADRs and threat-model draft |
| 2026-12-16 | R001–R012 | Approved feature scopes, all P0 priorities and current hard prerequisites | Explicit maintainer response to the roadmap review approving the proposed roadmap. Feature-specific readiness and integration gates remain pending. |
| 2026-12-16 | R001 | Approved → Ready → Specifying | Selection-readiness assessment verified SPECIFY prerequisites. Maintainer invoked `$speckit-specify for R001`. Draft specification created at the recorded base revision. G01 approval remains pending. |
| 2026-12-16 | R001 | Clarification completed within Specifying | Specification status was Approved when clarification began. Maintainer confirmed the trusted LAN boundary, offline restart, explicit first-time storage initialization, Firefox acceptance and local health/log review. Requirements-quality checklist revalidated. Planning remains pending. |
| 2026-12-16 | R001 | Second clarification completed within Specifying | Maintainer confirmed removed-disk data protection, offline manual local unlock after a full server reboot and a five-second ready-shell navigation limit. Active server disk protection under TH-018 is assigned to R001. R011 retains USB backup and recovery scope. |
| 2026-12-16 | R001 | Specifying → Planning | Maintainer invoked `$speckit-plan` after the approved specification was committed (`ab9b6cd`). Phase 0 research and Phase 1 design produced candidate architecture, threat/design review and validation strategy. Proposed ADR-006/settings, task/analysis and final G02 decision remain pending. |
| 2026-12-18 | R001 | Planning — IMPLEMENT entry ready | Maintainer approved reference Ubuntu/Docker, GitHub Actions, bounded protected journal and final T001; G02 recorded in feature validation. |
| 2026-12-18 | R001 | Planning → Implementing | Maintainer invoked `$speckit-implement`; T001–T024 completed with local evidence, T025 packaging acceptance blocked by lack of accessible authorized isolated Docker host. G03 remains blocked. |
| 2026-12-22 UTC | R001 | Implementing → Validating | G03 PASS, T001–T044 complete. Exact candidate evidence V079–V083 in R001 validation; G04/G05 remain pending. |
| 2026-12-22 UTC | R001 | Validating → Integration Ready → Integrated | G04 PASS (V086), approved PR #1 merged into protected `main` at `805ad544710b84a72c323de6f68207f8189074f9` (V087). Actual tree and post-integration checks verified. T045–T047 complete; G05 pending. |
| 2026-12-23 UTC | R001 | Integrated — corrective integration and review-ordering follow-up | Corrective G04 PASS, PR #2 merged at `862aba19f0489071a06f84890d889cae32890efb` (V091). Foundation-only G05 technical checks passed on the first and third attempts, protected verification failed (V092). ADR-018 review-ordering correction approved (V093), new G04/G05 pending. |
| 2026-12-23 UTC | R002 | Approved → Ready → Specifying | Maintainer invoked `$speckit-specify R002` after SPECIFY-readiness assessment, actual R001 prerequisite integration at `5c17fcbb753c435015ae419074b9fe6d193bbfc6` verified. Draft specification, requirements-quality review and validation record created on the dedicated R002 branch. G01 approval remains pending. |
| 2026-12-24 UTC | R002 | Specifying — G01 approved | The maintainer explicitly approved the clarified specification and its 16/16 requirements-quality review (V008). R002 is ready for planning and its own G02/IMPLEMENT readiness decisions. |
| 2026-12-24 UTC | R002 | Specifying → Planning | Maintainer invoked `$speckit-plan` after V008 G01 approval. Phase 0/1 design artifacts and proposed ADR-019 produced (V009). R002 security controls and risk dispositions, tasks, analysis and final G02 approval remain pending. |
| 2026-12-24 UTC | R002 | Planning — G02 approved | Maintainer approved the reviewed V012 design and applicable profile and risk scope. V013 records IMPLEMENT readiness and T001 completion. |
