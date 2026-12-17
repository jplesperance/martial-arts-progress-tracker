# ADR-005 — SQLite persistence, backup and restore

- Scope: database lifecycle, host storage, USB backup and recovery operations.
- Evidence revision: `a4071ab612307f135fc0a26593857686219219bd` on `main`, with uncommitted inception documents.
- Date (UTC): 2026-12-17.
- Evidence: [architecture](../architecture.md#deployment-and-operations), [requirements](../requirements.md#requirements-registry), [retention](../domain-model.md#data-lifecycle).

## Status, date and decision owner

**Approved** Date: 2026-12-17 Decision owner: Jesse Lesperance. SQLite, Docker, Ubuntu, a USB backup
destination, command-line operation, cron preference, and tolerable history loss of at
most seven days are confirmed. Persistence layout and backup format require approval.

## Context and decision drivers

APP-NFR-004–006 require a recoverable external backup, surviving a container replacement,
retaining a usable copy when the USB drive is unavailable and logging backup outcomes.
APP-SEC-006 allows old backups to retain superseded data until replaced, while newly
created backups must omit evidence removed from the active application.
P07, P08 and P14 mandate dependency control, reproducible delivery and verified migrations
and recovery. All sensitive data requires appropriate classification and protection.

## Options and tradeoffs

| Option | Consistency and retention | Operations | Cost |
|---|---|---|---|
| A. SQLite `VACUUM INTO` to staged backup | Consistent compact database copy with deleted database content removed | A live backup can consume CPU and I/O; verify before replacing | One operator command and temporary space |
| B. SQLite Online Backup API with separate sanitization of the copy | Consistent incremental copy; separate step removes residual deleted content from database file | Can reduce source disruption; additional sanitization and verification step | More command logic |
| C. Stop application, copy database and required recovery files | Can produce a consistent backup with correct shutdown; requires separate deletion sanitization | Scheduled service interruption and restart | Lower copy complexity, higher operator burden |

## Decision and rationale

Recommend retaining a single SQLite database. Place it on persistent host-backed local
storage outside the disposable container filesystem. Specify stable identities, foreign
keys, uniqueness and check constraints. Use short transactions, an explicit concurrency
policy, appropriate durability settings and version-controlled migrations. SQLite permits
one simultaneous writer, so measure concurrent saves and promotions.

For external backups, recommend option A, subject to runtime compatibility and load tests.
SQLite documents `VACUUM INTO` as a consistent, compact snapshot technique that removes
deleted content from the resulting database file. A failed or interrupted backup can
produce an incomplete destination and must be handled accordingly.

Proposed operator procedure:

1. Confirm the configured USB destination is the expected mounted device and has sufficient
   space and appropriate access protection. Use a unique staging path on that filesystem.
2. Generate a consistent database copy and include the schema version, timestamp, build
   identity and other recovery configuration required to support a compatible restore.
   Preserve credentials only in their protected stored form and handle runtime secrets
   through an approved recovery process.
3. Check database integrity and expected data, verify omitted obsolete assessment evidence,
   and ensure successful write completion. Publish the new backup only after verification.
4. Retain the previous usable copy until the replacement has been verified and made durable.
   Remove the obsolete managed copy according to the approved replacement procedure.
5. Record outcome and timestamp in an operator log and signal failure to the invoking
   shell or scheduler. Preserve the last valid backup on failure, including a missing
   USB destination. Schedule attempts through cron if desired, with a cadence sufficient
   to meet the seven-day history-loss target. Successful attempts, rather than scheduled
   attempts alone, determine compliance with that target.

Review protection of the USB drive, active database, database journals and logs. A compact
backup file addresses deleted SQLite content within the new snapshot. Decide separately
how the active storage, existing backup media and any temporary files must be sanitized
under the threat model. Raw scores, links and credentials belong only in their approved
stores.

## Consequences and residual risks

- The previous verified backup remains the recovery source if a replacement fails.
- Temporary space and elapsed backup time must be measured. Assess option B if snapshot
  cost interferes with app-local workflows.
- A missed cron run or unread failure log can lead to more than seven days of lost history.
  Operator review of backup logs remains necessary under the confirmed monitoring approach.
- The single home server remains a point of failure. Sensitive prior snapshots and physical
  USB exposure remain security concerns until reviewed.

## Rollout, rollback and verification

Define the database schema migration mechanism and a reproducible compatible deployment
artifact before implementation. Create and validate backups with synthetic fixtures. Test
container replacement, a full restore into a clean instance, an unplugged or full USB drive,
an interrupted backup, simultaneous writes, and removal of obsolete scores and video links
from the new backup. Check schema integrity and record candidate-specific evidence.

Before incompatible migrations, create a verified recovery copy. Exercise a supported
prior-schema upgrade with representative data and a compatible rollback or forward-recovery
procedure. During restore, validate the selected backup before replacing live storage.
The restore procedure must be authorized and document data loss relative to the recovery
point. Use ADR-004 to reconstruct any newer known promotions with recorded evidence gaps.

## Related and superseded ADRs

- Implements storage and recovery needs from [ADR-001](001-application-topology.md),
  [ADR-003](003-progression-and-rule-versioning.md) and [ADR-004](004-promotion-retention-and-recovery.md).
- Storage and backup authorization are subject to [ADR-002](002-identity-and-access.md).
- Supersedes none.

## Evidence register

| Option | Constraint fit | Benefits | Costs / risks | Evidence |
|---|---|---|---|---|
| A | Strong if verified | Compact consistent copy with deleted database content purged | I/O and temporary space; interruption handling | [SQLite VACUUM](https://www.sqlite.org/lang_vacuum.html) |
| B | Strong with verification and sanitization | Incremental backup | Extra cleanup procedure | [SQLite Online Backup API](https://www.sqlite.org/backup.html) |
| C | Conditional | Simple offline copy | Service downtime and sanitation procedure | APP-NFR-001–002, APP-SEC-006 |

## Validation and remaining work

- Repository inspection and SQLite documentation review completed. No database,
  backup command or recovery test currently exists.
- Proposed owners: maintainer for database and migrations, operator for USB access,
  scheduling and log review, security reviewer for storage protection and retention.
- Next action: approve the staged snapshot procedure and resolve storage protection,
  schedule and restore configuration before affected implementation. Validate backup and
  restoration on the actual supported environment prior to release.
