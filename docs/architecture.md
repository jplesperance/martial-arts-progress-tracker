# Application Architecture

Status: Draft | Owner: TBD | Last reviewed: TBD | Evidence revision: TBD

## Architectural drivers
The project initiator confirmed React for the UI, Python for the backend, SQLite
for persistence, and Docker packaging on the existing Ubuntu home server. The
first release must support local workflows during an internet outage and preserve
practice history across application restarts and manual restores. See
[APP-NFR-001–005](requirements.md#requirements-registry).

The React client, Python service, and SQLite store are the confirmed stack.
Framework selection, runtime versions, container layout, persistent storage paths,
and the API contract remain design decisions.

## System context
Describe actors, external systems, data and trust boundaries. Replace this placeholder with a verified or explicitly proposed Mermaid diagram.

```mermaid
flowchart LR
    U[Actor TBD] --> S[System TBD]
    S --> E[External dependency TBD]
```

## Component / runtime inventory
| Component | Responsibility | Interface | Data owned | Trust zone | State / evidence |
|---|---|---|---|---|---|

## Deployment and operations

Confirmed first-release context: run the Dockerized application on the practitioner's
Ubuntu home server and access it from a computer on the home network. Android and public deployment
are future directions. The local workflows must continue during an internet outage
while the computer can reach the server. External video playback is subject to
YouTube connectivity. The user can tolerate up to one week of app history loss.
Obsidian exports can help reconstruct written practice records. The first release
uses an Ubuntu backup command that writes to an external USB drive, with operator
scheduling through cron preferred. A backup log provides the operator with the outcome
of each attempt. After restore, an authorized instructor may manually reconstruct newer
confirmed promotions from available records. A recovered rank and promotion note can be
recorded with an explicit qualification-evidence gap where scores or gate decisions are
unavailable. Older backups may contain
assessment evidence removed from the active app until the backups are replaced.
The exact deployment topology and restore procedure for app-only records remain open.

## Cross-feature contracts
| Contract | Owner | Consumers | Version / source | Change strategy |
|---|---|---|---|---|
| Private YouTube video reference | Student attaches the link. Video owner manages YouTube access. | Recorded student and applicable style instructors | Phase 10 decisions. Playback happens in YouTube. | No YouTube API or app-managed upload or playback in the first release. Save draft grades when review is pending. |
| Dated Markdown file | Application export | Practitioner placing the file into Obsidian | APP-FR-007 and APP-SEC-005 | Manual file handoff. Filename convention and Markdown layout remain design details. |
| App backup to external USB | Ubuntu server operator | Operator restoring the app | APP-NFR-004 and APP-NFR-006 | Command-line handoff with cron preferred. Log the outcome. Define backup contents and the restore procedure before implementation. |

The app starts without imported curriculum or practice history. The practitioner may
enter selected older records manually through the ordinary workflow if needed.

## Quality attributes and tradeoffs
| Attribute / requirement | Design tactic | Verification | Risk |
|---|---|---|---|
| Recovery, APP-NFR-004 and APP-NFR-006 | Log a failed backup attempt and preserve the last usable backup. Use the USB copy for recovery, then manually reconstruct newer promotions where records permit. | Simulate USB unavailability and restore from a known older backup. Verify the operator can identify the failure from the log. | An unplugged drive can be missed until the operator reads the log. Promotion details recorded after the restored snapshot may be incomplete. |
| Promotion data protection, APP-SEC-006 and APP-SEC-007 | Require an instructor's explicit acknowledgment of which assessment evidence is removed or retained before confirming promotion. | Cancel before confirmation and verify no change. Confirm and verify the rank change and expected cleanup. | Confirmed promotions have no reversal workflow in the first release. |

## Decisions and uncertainties
The stack, host platform, packaging, and backup destination are confirmed Phase 8
decisions. Record material architectural decisions and tradeoffs in the
[ADR directory](adr/) before affected feature implementation. See the
[domain model](domain-model.md) and [threat model](security/threat-model.md) for
the evolving data and access boundaries.

### Proposed foundational ADRs

The following records are pending maintainer approval. They capture candidate designs
and alternatives under the confirmed first-release constraints.

- [ADR-001 — Application and deployment topology](adr/001-application-topology.md)
- [ADR-002 — Local identity and style-scoped authorization](adr/002-identity-and-access.md)
- [ADR-003 — Progression calculations and curriculum revisions](adr/003-progression-and-rule-versioning.md)
- [ADR-004 — Atomic promotion, assessment retention and historical recovery](adr/004-promotion-retention-and-recovery.md)
- [ADR-005 — SQLite persistence, backup and restore](adr/005-sqlite-persistence-and-backup.md)
