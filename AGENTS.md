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

## Implementation Rules

- Follow the project constitution.
- Preserve traceability to specification requirements.
- Implement API contract changes in the same change as
  their corresponding endpoints.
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
- Coordinate changes to shared interfaces and dependencies.
- Do not assume other worktrees contain current changes.

## Definition of Done

- Acceptance criteria satisfied.
- Relevant tests passed.
- Security requirements verified.
- API contracts synchronized.
- Documentation updated.
- Task status accurately recorded.
- Session handoff updated.
