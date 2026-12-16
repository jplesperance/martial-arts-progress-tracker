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

## Roadmap maintenance
Review downstream impact at each integration; preserve stable roadmap IDs, map to spec directories, record approved scope changes and decisions, replan stale downstream tasks. Use the bundled `manage.py roadmap --project PATH` for structural checks if available; it does not establish actual readiness or authorization.
