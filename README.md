# Martial Arts Progress Tracker

The tracker is intended to record martial arts practices, including katas and drills. Planned features include administration of styles and their associated forms and drills, configurable competency levels, and a dashboard showing progress and the requirements for the next level. R001 delivers the secure local application foundation.

## R001 development setup

R001 establishes the local application foundation. The approved target is Ubuntu 26.04.1
LTS amd64 with maintained Docker 28+; the authoring checkout can be a different system.
Use the pinned bootstrap sources and hashes in [deploy/toolchain.lock.json](deploy/toolchain.lock.json)
and verify provenance before extraction or execution. The current exact bootstrap
versions are CPython 3.13.18, uv 0.14.0, Node 26.15.1 LTS and pnpm 12.30.1. Reconcile any
version changes with the approved lock and candidate evidence. ADR-013 builds the static uv tool from verified source, and ADR-014 pins pnpm and the npm-free Node installation. ADR-016 pins the hardened Gitleaks and Trivy source builds, their Go graphs and executable identities.

From the repository root using the verified tools:

```sh
uv lock --check
uv sync --locked --no-default-groups --group dev --no-build
pnpm --dir frontend install --frozen-lockfile --ignore-scripts
```

The application dependency locks and Go/Cargo tool build locks are tracked. Review dependency updates, publisher provenance,
licenses and complete graph scopes before integration. See the
[R001 quickstart](specs/001-secure-application-foundation/quickstart.md) for verification and isolated deployment requirements.

The foundation includes configuration, explicit initialization, an initial Alembic
revision, SQLite integrity and identity checks, local structured diagnostics, a
read-only HTTP API, a React shell, and guarded deployment configuration.
Local maintenance includes verified current-head migration, explicit compatible
recovery and guarded replacement. Candidate build and audit commands, coverage
checking and configured GitHub Actions workflows are described in the
[CI configuration](deploy/ci-configuration.md).
For authorized isolated tests use the documented [operator contract](specs/001-secure-application-foundation/contracts/operations.md).
Run authoring-environment tests with `uv run --no-sync pytest -m 'not e2e'` and frontend
checks with `pnpm --dir frontend run test:coverage`. Packaged acceptance requires the
authorized isolated reference environment; G03 passed against the exact isolated candidate. G04 integration and G05 release remain pending. See the
[validation record](specs/001-secure-application-foundation/validation.md).

### R002 local accounts

The R002 application uses one student and one instructor account. An
authorized operator provisions each with the guarded server-local
`account create ROLE USERNAME` command and a hidden terminal prompt. Use
`account reset-password ROLE`, `account disable ROLE`, or `account enable ROLE`
for operator lifecycle management. In the browser, sign in over the trusted
HTTPS connection, change your own password, or sign out. Sessions expire after
two hours of inactivity or 24 hours from sign-in. Restarting the application
requires a fresh sign-in.

For an R001 installation, provision the separate integrity key and use the
guarded migration procedure before starting R002. See the
[R002 operator contract](specs/002-local-accounts-authorization/contracts/operations.md)
and [host setup](deploy/host-setup.md). Use the R002 validation record for current
candidate and release status.
