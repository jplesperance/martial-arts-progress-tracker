# Application Development Workflow

## Authority and scope
Constitution P01–P15 and gates G01–G05, Python controls PY-01–PY-13 (when adopted), approved application requirements, feature artifacts and accepted ADRs govern work. Conflicts block affected work until resolved. This is a custom companion workflow, not a native Spec Kit extension.

## Application inception
1. Run `$project-inception` to draft vision and application requirements, identify architecture/domain/security decisions and missing governance.
2. For existing code, use `$architecture-discovery`; assess architecture and threats using `$architecture-review`, `$threat-model`, `$secure-design-review` if installed. Use `$adr-writer` for material decisions. Record maintainer approval.
3. Run `$feature-decomposition` then `$roadmap-management`; review the dependency graph and approve scope and priorities.
4. Establish only shared contracts and architecture needed by near-term features. Keep detailed plans/tasks just in time.

## Per-feature lifecycle
| Stage | Invocation / activity | Gate / evidence |
|---|---|---|
| Selection | `$feature-readiness` for SPECIFY | Scope approved, dependencies understood |
| Requirements | `$speckit-specify`, `$speckit-clarify` | G01; link roadmap ID and APP requirements |
| Design | `$speckit-plan`, applicable threat/design/ADR reviews | G02 design evidence |
| Tasks | `$speckit-tasks`, `$speckit-analyze`, `$spec-kit-validation` | G02 task traceability and approvals |
| Start | `$feature-readiness` for IMPLEMENT | G01/G02, prerequisite integration, correct workspace |
| Delivery | `$speckit-implement` in bounded task groups | G03, actual tests and validation.md |
| Review | Applicable code/security/contract/dependency/documentation reviews | G04, fresh dependency audit if changed |
| Closeout | `$feature-closeout` pre-integration | G04; not yet Integrated |
| Integration | Authorized PR/merge; revalidate affected checks | Integration commit and evidence |
| Closeout | `$feature-closeout` post-integration; `$context-maintenance` | Roadmap update and downstream impact |
| Release | `$release-readiness` at release milestone | G05, fresh dependency audit and candidate-specific evidence |

Use your installed Spec Kit command names; older integrations may use slash commands. Missing custom skills: perform their required review manually, report limitations, never bypass gates. Do not run automatic commits or merges without authorization.

## Implementation entry and gate boundaries

Before invoking or continuing `$speckit-implement`, including its initial setup
and ignore-file steps, verify the active feature's recorded G01 and final G02
decisions in `validation.md`. The G02 record identifies the maintainer decision,
approval evidence, reviewed plan/tasks/analysis revision or content digests,
approved applicable controls/profile and disposition of blocking findings.
Verify that the current design matches the reviewed evidence and complete
`$feature-readiness` for IMPLEMENT. If these prerequisites are absent or stale,
return a blocked result before any implementation mutation. Checklist approval
is requirements-quality evidence. A native checklist-override option cannot
waive a constitutional requirement. This project preflight applies even when
the native skill's checklist scan passes; it is enforced by the executing agent
and must be verified at review. The installed skill itself is unchanged.

Specify the implementation task range for each `$speckit-implement` invocation
and stop at the designated G03 boundary. For R001 this means approved task T001
is completed through planning review before implementation, T002–T044 form the
implementation and G03 range, T045–T046 are G04 candidate/review tasks, T047 is
post-integration and T048 belongs to the release milestone. Native task-list
completion reporting must respect these separate lifecycle decisions. Pending
later gate tasks retain their actual unchecked state. The roadmap owner records
status according to the corresponding actual gate evidence.

Update the feature documentation affected by a behavior in the same change
under P12. Keep endpoint contracts synchronized and verified in the same change
under P06. The feature-level documentation/contract review verifies the complete
feature and resolves remaining drift before integration.

## Status transition rules
- Proposed → Approved or Deferred/Cancelled; approval is explicit.
- Approved → Ready only when selection prerequisites are verified; Blocked if unresolved.
- Ready → Specifying → Planning → Implementing → Validating → Integration Ready → Integrated → Released.
- Active states may move to Blocked or an earlier stage with documented reason; resolve before advancing. Deferred/Cancelled require approval. Integrated/Released regressions are tracked by follow-up features or explicit reversal evidence, not silently erased.
- Integration Ready requires G04, not a merge. Integrated requires actual approved integration revision on intended integration branch. Released requires G05 and authorized release evidence. A passing checklist alone is not proof.

## Parallel development
Use dedicated feature branches and worktrees; verify `git status`, `git branch --show-current`, `git worktree list`, active `.specify/feature.json` and `SPECIFY_FEATURE_DIRECTORY` where supported. Clear stale overrides. Record base revision and assigned roadmap ID. Coordinate shared migrations, interfaces and lockfiles; a dependency planned or completed in another unmerged worktree is not integrated. Revalidate against current integration branch before merging. Use a designated roadmap owner or approved serialized edit process; never infer locking from this Markdown file.

## Evidence conventions
Use `specs/<feature>/validation.md` with requirement/task/control/gate IDs, source revision, command or method, date, result (PASS/FAIL/NOT RUN/BLOCKED/NOT APPLICABLE), references and disposition. N/A requires rationale. Never claim unrun checks passed. Preserve stricter project standards. Keep session handoffs separate; no secrets. Do not move statuses based on estimates.

### Frozen candidate records

Before a G04 or G05 evaluation, freeze the tracked candidate revision and
resolved inputs and record in `validation.md` a stable locator for the approved
CI/review evidence store. The locator must resolve to the candidate-specific
record by the immutable evaluated commit SHA, gate and artifact/lock digests.
For each actual gate, store results, manifest, fresh audits, report digests,
findings and the maintainer's decision in the approved revision-bound CI or
restricted review record. Keep its identity and access available to reviewers.
The stable index must be committed before the evaluated candidate is frozen.
Use the record for the Integration Ready or release decision and do not modify
the tested candidate just to embed results or a roadmap status during its
evaluation. A tracked edit that changes the candidate requires a new identity,
re-execution of affected checks and the fresh audit evidence required at that
gate. G05 always requires fresh audits of all applicable resolved release graphs.
Reconcile precise result references and roadmap status through the next
separately authorized documentation/integration closeout change, retaining the
original evaluated revision and immutable evidence. Never transfer approval to
a changed or unverified candidate.

## Roadmap maintenance
Review downstream impact at each integration; preserve stable roadmap IDs, map to spec directories, record approved scope changes and decisions, replan stale downstream tasks. Use the bundled `manage.py roadmap --project PATH` for structural checks if available; it does not establish actual readiness or authorization.
