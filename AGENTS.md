# Project Engineering Instructions

## Project Overview

- Purpose: [Project purpose]
- Architecture: [High-level architecture]
- Technology stack: [Languages and frameworks]

## Authoritative Project Context

Read these files as applicable before beginning work:

- `.specify/memory/constitution.md`
- `README.md`
- `docs/architecture.md`
- `docs/adr/`
- `docs/security/threat-model.md`
- `.context/PROJECT.md`

For feature development, inspect the relevant files under
`specs/`, including:

- `spec.md`
- `plan.md`
- `tasks.md`
- `research.md`
- `data-model.md`
- `contracts/`

Do not create competing requirements or silently resolve
conflicts between authoritative artifacts.

## Feature Branch Management

- All new features must be implemented on dedicated Git feature branches.
- Use the Spec Kit Git extension to create feature branches.
- Feature branches must follow the naming convention `feature/{number}-{slug}`.
- Start new independent features from the current approved integration branch.
- Do not implement features directly on `main`.
- Verify that the active Spec Kit feature directory corresponds to the current Git branch before executing feature-specific commands.
- Do not assume switching Git branches automatically switches the active Spec Kit feature.
- Use `SPECIFY_FEATURE_DIRECTORY` when explicit feature selection is required.
- Use dedicated Git worktrees for concurrent feature development.
- Do not overwrite or modify another agent's worktree without authorization.
- Keep feature specifications, plans, tasks, implementation, tests, and validation evidence within the same feature branch.
- Do not commit, push, merge, or delete branches without explicit authorization.
- Complete all applicable constitutional, functional, and security validation gates before requesting feature integration.
- Use `$spec-kit-validation`, `$code-review`, `$security-review`, and `$documentation-sync` before requesting final review.
- Merge completed features through a reviewed pull request.
- Preserve completed feature specifications and validation evidence following integration.


## Session Initialization

Before implementation:

1. Inspect the current branch and working tree.
2. Identify the active feature and assigned task.
3. Read relevant specifications and architectural decisions.
4. Review applicable session handoffs.
5. Verify task dependencies and existing implementation.
6. Confirm that the proposed work is within scope.
7. Before any implementation mutation, including setup or ignore-file changes
   during a direct `$speckit-implement` invocation, read the active feature's
   `validation.md`. Verify a recorded maintainer-approved G01 and final G02
   decision referencing the reviewed plan, tasks, analysis, approved controls
   and current design revision or content digests. Verify IMPLEMENT readiness
   and that outstanding mandatory findings are resolved. If any of this evidence
   is missing, stale, blocked or inconsistent, stop implementation and report
   the unmet condition. Checklist completion or a checklist-override prompt
   cannot satisfy G02. Complete the preflight outside the implementation command.

## Implementation Rules

- Follow the project constitution.
- Preserve traceability to specification requirements.
- Implement API contract changes in the same change as
  their corresponding endpoints.
- Synchronize all affected feature documentation in the same change as the
  corresponding behavior under P12. Final documentation review is additional
  verification of consistency across the feature.
- Include applicable security and regression tests.
- Record material architectural changes in an ADR.

## Validation

Use the project's documented build, lint, test, and security
commands. Do not guess commands or bypass required gates.

Do not mark tasks complete until their acceptance criteria
have been satisfied and validation evidence recorded.

## Context Persistence

- Use `.context/PROJECT.md` for stable project knowledge.
- Use `.context/handoffs/` for session-specific handoffs.
- Use `docs/adr/` for approved architectural decisions.
- Use Spec Kit artifacts for requirements and task status.
- Do not overwrite another session's handoff.
- Record the base commit, branch, and validation evidence.

## Concurrent Development

- Use a dedicated branch and worktree for concurrent changes.
- Work only on the assigned task and component boundaries.
- Coordinate changes to shared interfaces and dependencies.`
- Do not assume other worktrees contain current changes.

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

## Feature Roadmap and Development Sequencing

The application feature roadmap is maintained in `docs/roadmap.md`.

### Application-Level Planning

- Establish application-wide objectives, architecture, security requirements, engineering constraints, and feature dependencies before substantial feature implementation.
- Maintain stable roadmap identifiers for all planned features.
- Maintain cross-feature requirements separately from feature-specific implementation details.
- Record foundational architectural decisions in approved ADRs.

### Feature-Level Planning

- Use rolling-wave planning.
- Maintain high-level scope and dependencies for all planned features.
- Generate detailed specifications, implementation plans, and tasks primarily for features approaching implementation.
- Do not generate detailed task lists for unrelated future features without explicit authorization.
- Derive implementation plans and tasks from the current repository architecture and approved decisions.
- Reference the applicable roadmap identifier in each feature specification.

### Dependency Management

- Verify prerequisite feature status before beginning implementation.
- Identify shared interface, data model, security, infrastructure, and dependency requirements.
- Do not assume that planned functionality has already been implemented.
- Distinguish existing capabilities from proposed capabilities.
- Document and obtain authorization for material changes to feature dependencies.

### Feature Execution

- Execute the applicable Spec Kit lifecycle independently for each feature.
- Complete G01 and G02 before implementation.
- Complete G03 before asserting implementation completion.
- Complete G04 before integration.
- Complete G05 before release.
- Invoke `$speckit-implement` only for explicitly authorized implementation task
  groups. Stop at the feature's designated G03 completion boundary. Execute
  integration, post-integration and release tasks through their respective
  reviewed workflows when the actual authorized candidate or event exists.
  Leave those tasks pending until their acceptance evidence exists.
- Use applicable engineering and security review skills.
- Record validation evidence in the designated feature validation artifact.

### Concurrent Development

- Parallelize only features with compatible dependencies and implementation boundaries.
- Use dedicated feature branches and isolated worktrees.
- Verify the active Spec Kit feature directory before modifying project artifacts.
- Coordinate modifications to shared interfaces, database migrations, and dependency lockfiles.
- Revalidate affected functionality following integration of concurrent changes.

### Feature Completion

- Update feature status only when supported by verification evidence.
- Update persistent project context following material implementation discoveries.
- Evaluate implementation discoveries for impact on downstream features.
- Reconcile affected specifications and plans before dependent implementation begins.
- Update the roadmap with the feature specification location and integration revision.

The roadmap coordinates feature delivery. It does not replace authoritative Spec Kit feature specifications, plans, tasks, or approved architectural decisions.

## Application-level planning and feature sequencing

- Read the approved constitution, engineering standards, `docs/product-vision.md`, `docs/requirements.md`, `docs/roadmap.md`, architecture, domain model and relevant accepted ADRs before substantial feature planning.
- Use `$project-inception` for project onboarding, `$feature-decomposition` for feature slicing, `$roadmap-management` for sequencing and status reconciliation, `$feature-readiness` before specifying and implementing, and `$feature-closeout` before and after integration.
- Maintain immutable R IDs separately from Spec Kit feature directory numbers; link APP requirement IDs and feature spec paths. Keep cross-feature requirements canonical in application requirements, feature details in Spec Kit.
- Use rolling-wave planning. Plan shared interfaces and security architecture early; defer detailed future plans and tasks until needed.
- Distinguish SPECIFY readiness from IMPLEMENT readiness. Require actual prerequisite integration or an explicitly approved alternative before implementation. Apply G01–G05 and applicable PY controls; record evidence in feature validation.md.
- Use dedicated branches and worktrees for concurrent features. Verify active feature directory and branch. Coordinate shared contracts, migrations and lockfiles. Serialize roadmap edits through its designated owner.
- Never infer integration, release, risk acceptance or authorization from a checked task, generated memory, or another worktree. Preserve stricter requirements; do not commit, merge, push or deploy without authorization.
- Update project context and assess downstream impact on approved feature closeout. See `docs/development-workflow.md` for status semantics.

## Definition of Done

- Acceptance criteria satisfied.
- Relevant tests passed.
- Security requirements verified.
- API contracts synchronized.
- Documentation updated.
- Task status accurately recorded.
- Session handoff updated.
