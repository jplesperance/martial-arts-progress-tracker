# Project Context

## Application inception

- On 2026-12-16, the project initiator confirmed that this application is a multi-style
  revamp of the earlier Wing Chun tracker. The application checkout is greenfield.
  At revision `a4071ab612307f135fc0a26593857686219219bd`, it contains planning and
  governance artifacts and no application implementation.
- The product direction and supporting decisions are recorded in
  [Product Vision](../docs/product-vision.md). Testable cross-feature requirements
  belong in the [Application Requirements registry](../docs/requirements.md).
- Phases 1 and 2 are complete. The initial release serves one person through separate
  student and instructor accounts. Instructors own style curricula and standards and
  provide grades. The recorded student and the style's instructors can view recordings
  and grades. See [Users and stakeholders](../docs/product-vision.md#users-and-stakeholders).
- Phase 3 is complete. The practice journey includes single-style daily templates,
  Markdown export of written logs, weekly full-session video assessment, and immediate
  repetition counts. The app shows readiness once the minimum form repetitions and
  applicable graded gates are satisfied. An instructor confirms the level change.
  See [User journeys](../docs/product-vision.md#user-journeys).
- Phase 4 is complete. The first release uses editable daily templates, fresh curricula,
  and private YouTube video references. See [Scope and non-goals](../docs/product-vision.md#scope-and-non-goals).
  The app starts without historical practice data or an import workflow.
- Phase 5 is complete. The user confirmed planning the upcoming week, independent session edits, and written logs
  with planned and actual activities. Phase 9 established sectional minimums alongside full-form minimums. Sectional
  repetitions retain the refinement type for future AI-assisted planning. Instructors use
  the [1–5 performance scale](../docs/product-vision.md#instructor-performance-scale)
  and mark gates as met. Advancement requires a separate full-form repetition minimum
  for each required form and all gates to be met in a single weekly assessment.
- Phase 6 is complete. Computer access to the home-network server and app-local
  workflows continue during internet outages while the server is reachable.
  Android and public deployment are future directions. A representative one-hour
  practice should take five to ten minutes to log, and up to one week of lost app
  history is tolerable. Manual backup is the first-release approach. The backup
  restore procedure remains open.
  See [Deployment and operations](../docs/architecture.md#deployment-and-operations).
- Phase 7 is complete. The first release uses separate local credentials and minimal
  Markdown exports with a promotion note after confirmed advancement. After promotion,
  the app retains the final passed scores and gate decisions and removes all video
  references and other weekly scores for the completed level, subject to the Phase 9
  exception for superseded assessments. Older backups may retain removed evidence until replaced.
  See [Security requirements](../docs/requirements.md#requirements-registry).
- Phase 8 is complete. The first release uses React, Python, and SQLite, packaged
  with Docker for the Ubuntu home server. Manual backups go to an external USB
  drive. Exact framework and toolchain versions and the restore procedure remain
  open. See [Application Architecture](../docs/architecture.md#architectural-drivers).
- Phase 9 is complete. Form competency determines style rank, full-form repetitions
  from earlier levels do not carry forward, and revised rules govern in-progress
  advancement immediately. Completed promotions remain intact. Weekly assessments
  address style rank, and an instructor confirms rank changes. Only a promoted form
  starts a new count. A changed gate requires a new assessment, with the original
  preserved as historical evidence. Superseded scores and gate decisions survive rank
  promotion without the video reference. SLT Level 1 accepts any one of the specified
  refinement categories for the focused repetition per section. Exact rank mapping
  remains a curriculum configuration decision.
  See [Shared Domain Model](../docs/domain-model.md).
- Phase 10 is complete. The student pastes a private YouTube link, the instructor
  opens it in YouTube and may save grades as drafts pending review, and the practitioner
  places dated Markdown exports into Obsidian manually. The Ubuntu backup command writes
  to USB, with operator-managed cron preferred. Existing logs stay outside the app as
  reference material. See [External handoffs](../docs/architecture.md#cross-feature-contracts).
- Phase 11 is complete. A log is sufficient for checking backup outcomes. Before
  confirming a promotion, the instructor acknowledges the specific data that will be
  removed. Reversal is outside first-release scope. After restoring an older backup,
  the operator may manually reconstruct newer promotions from records.
  See [Quality attributes and tradeoffs](../docs/architecture.md#quality-attributes-and-tradeoffs).
- Phase 12 and application inception are complete. First-release acceptance covers
  full style-rank promotions in Wing Chun and a second style, dashboard updates after
  logging, and one actionable refinement identified from assessment and practice logs.
  Manual promotion recovery records the attained rank, promotion note and any
  qualification-evidence gap. See the
  [acceptance criteria and open questions](../docs/requirements.md#first-release-acceptance).
  The next planning step is feature decomposition. Implementation readiness and
  acceptance execution are pending.
- Architecture review was completed against the inception baseline. ADR-001 through
  ADR-005 are [proposed architectural decisions](../docs/architecture.md#proposed-foundational-adrs)
  awaiting maintainer review. The records preserve the confirmed stack and product
  constraints. Runtime and security verification remain pending, and no G02 approval
  has been recorded.
- The initial [system-level threat model](../docs/security/threat-model.md) now records
  first-release data flows, proposed classifications, 27 STRIDE and business-risk scenarios,
  conditional target risks, and planned negative tests. Maintainer review, open design
  decisions, risk dispositions and implementation evidence remain pending.
- The first-release [feature roadmap](../docs/roadmap.md) contains 12 approved feature
  slices (R001–R012), maps all 28 draft application requirements and 27 threats, and
  defines hard prerequisites and an integrated release milestone. The maintainer approved
  the proposed roadmap on 2026-12-16, including scopes, P0 priorities and hard dependencies.
  R001 has no hard prerequisites and was assessed READY for SPECIFY. On maintainer
  invocation it entered Specifying on `feature/001-secure-application-foundation` at
  base revision `a4071ab612307f135fc0a26593857686219219bd`.
  See the [specification](../specs/001-secure-application-foundation/spec.md)
  and [requirements quality checklist](../specs/001-secure-application-foundation/checklists/requirements.md).
  The specification was marked Approved before the clarification session. On 2026-12-16,
  the maintainer confirmed trusted home LAN access (excluding guest and untrusted networks
  and the internet), offline restart of an installed instance, explicit operator initialization
  of new storage and safe failure if existing storage is missing, the current stable desktop
  Firefox acceptance target, and manual health and diagnostic log checks. These decisions
  refine OQ-02/03 and TM-D01/07. A second clarification session confirmed protection
  against unauthorized reading of a physically removed active server disk and permitted
  manual local storage unlocking after a full server reboot without internet access.
  The ready shell must become usable within five seconds of fresh navigation on the
  defined home-network test profile, both with and without internet access.
  These decisions add active-server TH-018 protection to R001 and refine TM-D05. USB
  backup protection and recovery remain allocated to R011. The decisions are recorded
  in the R001 specification.
  The approved specification and planning baseline were committed at `ab9b6cd`.
  On 2026-12-16 the maintainer invoked `$speckit-plan`, and R001 entered Planning.
  [R001 plan](../specs/001-secure-application-foundation/plan.md), [research](../specs/001-secure-application-foundation/research.md),
  [data model](../specs/001-secure-application-foundation/data-model.md), interface contracts,
  quickstart and [proposed ADR-006](../docs/adr/006-r001-foundation-design.md) describe the
  proposed single bundled React/FastAPI application image, Caddy ingress, SQLite/Alembic
  on guarded encrypted storage, local manual unlock, pinned dependencies and candidate
  verification. These are design recommendations, pending maintainer approval. The
  G02 post-task/analysis decision, actual host settings, CI configuration, acceptance and
  runtime evidence remain pending. G03–G05 have not run. R002–R012 remain Approved.


### R001 analysis remediation (2026-12-17)

The task plan now includes an explicit T001 G02 preflight before implementation
setup, a bounded T002–T044 G03 implementation scope, same-change documentation
and contract verification, separate candidate-specific G04/G05 evidence and the
[ASVS 5.0.0 verification matrix](../specs/001-secure-application-foundation/security-verification.md).
Existing approved specification and contextual architecture/data-model decisions
are preserved. The maintainer subsequently approved trusted-LAN IPv4/IPv6,
internal mTLS, tracker.home.arpa with HSTS, protected host journald and manual
review and remediation targets. The maintainer subsequently approved the two
R001-only ASVS target gaps: retain conventional LUKS2 with required integrity and
recovery controls (V11.3.3) and protected journald/manual review with bounded
retention and documented escalation (V16.4.3). Reassess authenticated storage and
logging separation at R002 G02 before account data/authenticated activity; the
R001 approval does not extend to R002. On 2026-12-18 the maintainer confirmed the approved Ubuntu 24.04 amd64/Docker
28+ reference target, GitHub Actions and bounded protected journald. R001
ADR-006 and feature-specific engineering controls are approved, CHK041–044
requirements-quality re-review and T001 are complete, and G02 / IMPLEMENT
entry are recorded in the [validation index](../specs/001-secure-application-foundation/validation.md).
The existing workstation is an authoring environment; verify bootstrap
artifacts before dependency resolution in T002/T003/T004, actual isolated
host profile and controls at T024–T032, actual CI before G04, and home-server
configuration before authorized deployment. On 2026-12-18 R001 entered Implementing: verified bootstrap tools, Python and frontend locks, the local application and SQLite foundation, read-only HTTP API, React shell and guarded deployment configuration. T001–T024 have recorded local evidence. On 2026-12-21 Docker became accessible on the Parrot authoring workstation, and the pinned app image built and passed preliminary offline smoke together with the pinned Caddy version check (V029). T025/T026 still require the approved isolated Ubuntu/Docker reference profile. The maintainer authorized local persistence, maintenance and verification/CI coding while isolated acceptance remains pending. V030–V034 record the continuation: local persistence/maintenance and candidate-build/coverage tooling tasks completed, verification/CI tooling authored with remaining candidate/disposition and protected review integration work. T025/T026/T032 and T038 onward remain pending. G03 is blocked; G04/G05 remain NOT RUN. See the feature validation record and implementation handoff.


### R001 reference profile revision (2026-12-21)

The maintainer approved Ubuntu 26.04.1 LTS amd64 as the revised isolated reference OS in [ADR-007](../docs/adr/007-r001-reference-profile-revision.md). Docker minimum, compatible Compose, reference resources, trust boundaries and all acceptance and security controls remain binding. Verified the feature branch is published and cloned at `63fe0c3ced337fe238ff64c4f395799ec67382ba`, with the baseline locked tests reproduced on the supplied authoring host. Actual isolated runtime verification remains pending, as recorded in the feature validation index. The existing host has an unrelated service; avoid altering its global configuration or rebooting it.

The maintainer subsequently authorized a dedicated 2-vCPU/4-GiB Ubuntu 26.04.1 guest on the test host. Isolated reference provisioning and candidate B (`70724a5aaae0553a3e34b7b3a8cace93caa4a0bb`) testing are recorded in V038–V044. The IPv6 neighbor-discovery correction passed verified trusted dual-family HTTPS. Actual mTLS, denial paths, encrypted-storage recovery, Firefox diagnostic runs and offline reboot were exercised. G03 remains blocked by the packaged HTTP 431 pre-routing error header mismatch, outstanding vulnerability remediation/review and remaining candidate evidence. Local overall and per-file coverage floors passed in V044. Review the validation artifact before resuming. The guest remains available with the synthetic disk locked, services stopped and guest WAN restored for further candidate builds.

On 2026-12-21 the maintainer approved the narrowly scoped Caddy parser-generated HTTP 431 header exception in [ADR-008](../docs/adr/008-r001-caddy-parser-431.md), recorded against reviewed design digests in V045. All routed responses retain applicable security/cache headers. Actual candidate verification and remaining G03 supply-chain, journal and review gates are required.

Candidate `1d559f4cef5d397c8000f67ab72b743ac85088b6` passed ADR-008 on both families, formal online/offline/restart/reboot Firefox and packaged HTTP checks (V046), zero upstream traffic on independent parser 431 attempts and unchanged storage. Additional required malformed HTTP/1.1 requests exposed separate parser 400/501 errors lacking headers (V047), pending explicit maintainer resolution. G03 remains blocked.

On 2026-12-22 UTC, the maintainer approved the enumerated Caddy parser 400/501 provision in [ADR-009](../docs/adr/009-r001-caddy-parser-400-501.md). The Python base was pinned to official Debian Trixie at the same CPython 3.13.18 to address CVE-2025-7458, with unused system pip removed from derived Python stages. V051/V052 record actual remediated candidate d0f5ab1 packaged and storage acceptance and T025/T026/T032 completion. The full G03 gate remains blocked pending remaining image findings, verification-tool/independent review and protected evidence. V053 documents a repeat-build stage-tag collision and correction; do not reuse source-only stage tags.

V056–V059 record the corrected unique stage tags verified by two clean builds of `4268fbdb3ba666bc45b3257fd75ce6e17636ea5a`, successful exact-candidate audit retry and maintainer-approved non-applicability for the single remaining critical CVE-2023-45853 in the verified Node base/frontend stage. The other 574 grouped findings remain open. 37/44 G03 tasks are checked; T038–T044 remain outstanding. The exact current restricted audit and partial-review locations are in the validation record.

ADR-010 and V060–V065 record the approved switch to official Alpine 3.25/musl images for Python runtime/build and Node frontend build. Exact pins in `deploy/toolchain.lock.json`; unchanged Python/Node versions/application locks. Audit verifies both musl builder and glibc host npm graphs and registry signatures. Two retained clean builds and actual Alpine candidate `3cf7214f119358f6ae9af0a6df7cbeb26d9e4139` packaged/offline/recovery acceptance passed. Fresh exact V065 audit yielded 13 runtime and 111 grouped overall findings (53 high, zero critical). G03 remains blocked on individual vulnerability and independent review evidence, T038–T044. Test guest services stopped, disposable disk locked and WAN restored.

ADR-011/012 and V066–V070 capture the signed Alpine security patches and locked custom Caddy 2.11.9 source build with Go 1.27.5. The maintainer approved ADR-013 (static uv 0.14.0 on Rust 1.100.1 with patched RSA), ADR-014 (native pnpm 12.30.1 and Node 26.15.1 LTS with the same frontend package identities), ADR-015 (enumerated parser exceptions and HTTPS HTTP/1.1 only), and ADR-016 (patched standalone scanner source builds). Independent source and linked graph evaluations and narrow maintainer-approved non-applicability scopes are recorded in V071–V075. Actual source-based scanners, both independent clean builds, full isolated acceptance, fresh candidate audits and reviewed aggregate G03 evidence remain required. The dedicated guest system disk was expanded to 80 GiB; its separate disposable encrypted volume was verified unchanged, stopped and locked before the new candidate.

**R001 G03 status (2026-12-22 UTC, historical): G03 PASS, T001–T044 complete.** Exact validated clean source `72cf8bfb8133e5c61ca8b0ee8e14cc4d7c8ad335`; immutable candidate A SHA `fefa51ef732c8a6482f5365c751f5a6bc78341327426fde4ae2888669a6cc8a4`, B `32fd9a8a116adba5029e53b941e877b9826dfcddaafe6029bd38b802dfa153b0`, audit `60fb36a7fc501aae182ec019f4d4aa916b6eb5f941cd31e22812979d36c8beec`, review index `f6bc223b850ff07d1b22515b6cd28bd97d911c11580dc68cd8b085d54c279a8a`. See V079–V083 of R001 validation for protected locators, actual aggregate PASS and exact task acceptance. All six derived images and linked standalone scanner graphs clean; 43 matching source/base non-applicabilities specifically approved, raw findings retained. G04/G05 pending, roadmap Validating. R002 cannot start implementation until actual R001 integration or approved alternative; reassess V11.3.3 and V16.4.3 at R002 G02. Dedicated guest remains stopped with disposable marker removed and volume locked, WAN restored. Earlier blocked context entries are historical.


### R001 integration (2026-12-22 UTC)

**R001 initial integration: Integrated.** G04 passed for the exact proposed merge `bc2aa7e4a9324687e9892c7bc8f7f33b054ad745`, run 50992812446, original audit/review attempt 2 and targeted quality/aggregate retry attempt 3. The maintainer approved the exact protected evidence and integration readiness, then expressly authorized merging PR #1. Actual protected `main` integration revision `805ad544710b84a72c323de6f68207f8189074f9` preserves both approved parents and the exact reviewed tree `4405916e2c3f8e27cbf7cd02a66e006dfe1dad42`. Post-integration local Python and frontend quality, tests, coverage and OpenAPI contract verification passed. The immutable reviewed evidence and final decision are indexed in [V086–V087](../specs/001-secure-application-foundation/validation.md#r001-g04-and-integration-evidence). T045–T047 completed. G05/T048 remains pending; no release or deployment has occurred.

R002 now has its actual R001 integration prerequisite satisfied. Its account/authorization design must use the integrated local HTTPS/HTTP1.1, internal mTLS, storage initialization and migration, protected diagnostics, status interface and verification/evidence controls. Reassess the two approved R001-only ASVS gaps (V11.3.3 authenticated storage and V16.4.3 incident review/logging) at R002 G02 before authenticated activity or account data. R011 retains its USB backup and controlled restore scope and R004/R006 prerequisites; reuse the integrated storage/recovery contracts and review encryption/key separation at its design gate. R002 and R011 statuses remain Approved pending their respective readiness decisions.

### R001 protected review ordering correction (2026-12-23 UTC)

Corrective G04 passed and PR #2 merged into protected main at
`862aba19f0489071a06f84890d889cae32890efb` (V091). Foundation-only G05
technical acceptance passed on attempts 1 and 3 of run 51252619255.
Protected verification failed because approval occurred before review locator
binding; attempt 2 failed the generic candidate build before audit. The
maintainer approved ADR-018 to require the exact sealed evidence ref before
requesting protected approval. The corrective branch
`fix/r001-protected-review-ordering` subsequently passed fresh G04 and was merged
as PR #3, with final G05 acceptance recorded below. The first application release
milestone still includes R001–R012.


### R001 foundation readiness closeout (2026-12-23 UTC, current)

**R001 Integrated and foundation-only G05 PASS. T001–T048 complete.** Protected `main` at `5c17fcbb753c435015ae419074b9fe6d193bbfc6` is the actual final corrective integration and G05 candidate source. PR #3 passed all eight G04 checks and matched the reviewed proposed merge tree. Fresh G05 run 51381981138 attempt 2 passed all eight CI checks and exact protected maintainer approval at 21:11:22 UTC. Actual acceptance included 119 Python tests, 90.20% combined coverage, all 28 packaged tests and 20 Firefox loads (max 0.678 s), full dependency/provenance and security/contract reviews, fresh init/recovery and offline reboot on the patched isolated reference guest. The dedicated guest is stopped and disposable disk locked. See [V094–V096](../specs/001-secure-application-foundation/validation.md#r001-final-corrective-integration-and-g05-closeout) and [final sealed G05 decision](https://github.com/jplesperance/martial-arts-progress-tracker/commit/b38d80e087e2958294ec02a71a27f588a231a3aa). Earlier blocked/failed entries above are historical.

The foundation release-readiness milestone is complete. Actual product publication/deployment remains a separate authorized activity, and the full first application release still includes R001–R012. The [roadmap](../docs/roadmap.md) records the verified integration revision and downstream dependencies.

**Hosted CI patch follow-up:** Jesse explicitly accepted temporary hosted-kernel risks for Ubuntu 24.04 Azure USN-9899-1 (including CVE-2026-139281) and AWS CVE-2026-139281 on the current R001 G05 attempt. These are applicable residual risks, and the isolated guest was patched to `7.0.0-56-generic`. At the next integration/release check or provider patch availability, and no later than **2027-01-22 19:52 UTC**, verify actual hosted running kernel and signed package versions for both variants against the publisher fixes. Reassess at material changes and before any broader/public release. See [temporary exceptions and remediation](../specs/001-secure-application-foundation/validation.md#temporary-g05-hosted-kernel-risk-acceptances). The maintainer's rationale is limited personal use and disproportionate CI hardening costs at the foundation stage.

**R002 next:** R001's integration prerequisite is satisfied. Perform the R002 SPECIFY-readiness assessment and its own G01/G02 and IMPLEMENT-readiness decisions. Preserve the integrated storage initialization/migrations, local HTTPS/HTTP1.1 and internal mTLS, protected diagnostics and verification interfaces. Reassess ASVS V11.3.3 authenticated storage and V16.4.3 incident review/logging before accounts or authenticated activity. R011 retains USB backup and controlled restore and its approved dependencies. R002 remains Approved until its own readiness decision is recorded.
