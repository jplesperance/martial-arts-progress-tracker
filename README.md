# Martial Arts Progress Tracker

This is an application where you can track your martial arts practices, including Katas and drills performed during practice.  The admin section allows you to add new martial arts styles, and their associated forms and drills.  You are also able to set up to 10 levels of competency for tracking across katas and drills.  The dashboard show your progress in your currently martial arts styles and show you what is needed to reach next progression level.

## R001 development setup

R001 establishes the local application foundation. The approved target is Ubuntu 26.04.1
LTS amd64 with maintained Docker 28+; the authoring checkout can be a different system.
Use the pinned bootstrap sources and hashes in [deploy/toolchain.lock.json](deploy/toolchain.lock.json)
and verify provenance before extraction or execution. The current exact bootstrap
versions are CPython 3.13.18, uv 0.14.0, Node 26.15.1 LTS and pnpm 12.30.1. Reconcile any
version changes with the approved lock and candidate evidence. ADR-013 builds the static uv tool from verified source, and ADR-014 pins pnpm and the npm-free Node installation.

From the repository root using the verified tools:

```sh
uv lock --check
uv sync --locked --no-default-groups --group dev --no-build
pnpm --dir frontend install --frozen-lockfile --ignore-scripts
```

The application dependency locks and Go/Cargo tool build locks are tracked. Review dependency updates, publisher provenance,
licenses and complete graph scopes before integration. See the
[R001 quickstart](specs/001-secure-application-foundation/quickstart.md) for remaining
implementation, verification and isolated deployment requirements.

The foundation includes configuration, explicit initialization, an initial Alembic
revision, SQLite integrity and identity checks, local structured diagnostics, a
read-only HTTP API, a React shell, and guarded deployment configuration.
Local maintenance includes verified current-head migration, explicit compatible
recovery and guarded replacement. Candidate build and audit commands, coverage
checking and draft GitHub Actions workflows are described in the
[CI configuration](deploy/ci-configuration.md).
For authorized isolated tests use the documented [operator contract](specs/001-secure-application-foundation/contracts/operations.md).
Run authoring-environment tests with `uv run --no-sync pytest -m 'not e2e'` and frontend
checks with `pnpm --dir frontend run test:coverage`. Packaged acceptance requires the
authorized isolated reference environment and is currently blocked. See the
[validation record](specs/001-secure-application-foundation/validation.md).
