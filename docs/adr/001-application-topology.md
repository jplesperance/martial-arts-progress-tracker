# ADR-001 — Application and deployment topology

- Scope: first release and the web API boundary.
- Evidence revision: `a4071ab612307f135fc0a26593857686219219bd` on `main`, with uncommitted inception documents.
- Date (UTC): 2026-12-17.
- Evidence: [architecture](../architecture.md#architectural-drivers), [requirements](../requirements.md#requirements-registry), [vision](../product-vision.md#scope-and-non-goals).

## Status, date and decision owner

**Approved** Date: 2026-12-16 Decision owner: Jesse Lesperance. The technology stack and home-server deployment
are confirmed inception decisions. The deployment layout and module boundaries require approval.

## Context and decision drivers

- APP-NFR-001–002 and APP-NFR-005 require computer access over the home network, local
  operation during internet outages, and persistent data on an Ubuntu Docker host.
- APP-NFR-003 targets at most ten minutes of active entry after a representative practice.
- APP-FR-004, APP-FR-011 and APP-FR-012 require consistent progression and rule changes.
- APP-FR-007–008 and APP-FR-015 need restricted export, video-reference, assessment and recovery workflows.
- One person operates two accounts. Android and public deployment are deferred.
- P03 and P06 of the [constitution](../../.specify/memory/constitution.md) require justified
  component boundaries and verifiable contracts.

## Options and tradeoffs

| Option | Operational cost | Availability and security | Growth and change |
|---|---|---|---|
| A. Single application deployment | One application image, one database and a host backup command | One origin for browser and API; a host outage affects the application | Internal modules can evolve independently within the deployment |
| B. Independently deployed React and Python containers | Two deployments and additional version and network coordination | Can serve them through one reverse proxy; additional release and health dependencies | Independent frontend release cadence |

Both options retain React, Python, SQLite, and Docker. Independent deployment is viable but
offers limited immediate value for the first-release workload.

## Decision and rationale

Recommend option A. Build the React assets and package them together with a Python application
so the browser uses one application origin. Use a documented HTTP API as the boundary for
current and future clients. Keep the database on persistent host-backed storage.

Proposed logical modules within the Python application:

| Module | Responsibility |
|---|---|
| Identity and access | Local accounts, sessions, roles and style authorization |
| Curriculum | Styles, activities, sections, refinement areas, templates and rule definitions |
| Practice | Session plans, completed activities and log history |
| Progression and assessment | Eligibility, competency, weekly grades, promotion and evidence lifecycle |
| Reporting and export | Authorized dashboard projections and Markdown export |
| Persistence and operations | Database transactions, migrations, and a host-invoked backup/restore interface |

The API delegates domain decisions to the relevant backend modules. The UI consumes their
results. The backup command uses the persistence interface and the browser opens YouTube
directly. Obsidian receives downloaded files.

Select the Python framework, supported runtime version, HTTP server, reverse proxy or TLS
termination, and browser targets after comparing dependency, authentication and migration
requirements. Those selections remain open.

## Consequences and residual risks

- A single deployable reduces operational coordination and makes cross-module transactions
  straightforward.
- The home server and database are single points of failure. ADR-005 addresses recovery.
- Future public deployment or independent scaling may justify a new topology decision.
- Module contracts need tests and clear ownership to avoid coupling through incidental database access.

## Rollout, rollback and verification

Before implementation, resolve framework and version choices, document the proposed
deployment and trust boundaries, and define the OpenAPI contract for each exposed endpoint.
During implementation, prove offline browser workflows, same-origin delivery, the absence
of runtime CDN or cloud-login dependencies, and data persistence after container replacement.
Record the candidate, installed dependency inventory and applicable audit evidence. Use
ADR-005 for migration or upgrade rollback and recovery.

Revisit this decision if target load repeatedly exceeds the agreed performance envelope,
public deployment changes the trust model, or release coordination becomes materially costly.

## Related and superseded ADRs

- Depends on [ADR-002](002-identity-and-access.md) and [ADR-005](005-sqlite-persistence-and-backup.md)
  for access and storage design.
- Supports [ADR-003](003-progression-and-rule-versioning.md) and [ADR-004](004-promotion-retention-and-recovery.md).
- Supersedes none.

## Evidence register

| Option | Constraint fit | Benefits | Costs / risks | Evidence |
|---|---|---|---|---|
| A | Fits confirmed first-release context | Fewer operational dependencies | Single deployment failure domain | APP-NFR-001–005 and P03 |
| B | Fits the same stack | Independent UI deployment | Added coordination and configuration | Architectural alternative; no workload benchmark yet |

## Validation and remaining work

- Repository inventory and `git diff --check` completed before drafting. Implementation and runtime checks are pending.
- Proposed owners: project maintainer for stack refinements and design approval, operator for host deployment.
- Next action: approve the topology and settle the framework/runtime decisions before affected G02 reviews.
