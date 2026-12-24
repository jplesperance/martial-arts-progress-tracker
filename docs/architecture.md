# Application Architecture

Status: Approved | Owner: Jesse Lesperance | Last reviewed: 2026-12-17 | Evidence revision: `1a0f930` plus maintainer approval metadata in the working tree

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
The diagram describes the confirmed first-release product boundaries and the
approved R001 deployment refinement in [ADR-006](adr/006-r001-foundation-design.md).
Actor roles, the local deployment and separate external handoffs are approved
inception constraints. The specific component configuration and security controls
were approved for R001 G02 on 2026-12-18; no implemented deployment is evidenced.

```mermaid
flowchart LR
    S[Practitioner / instructor browser] -->|Trusted IPv4/IPv6 LAN HTTPS| P[Local application ingress]
    P -->|Internal mTLS| A[Bundled React and Python application]
    A --> DB[(Protected SQLite storage)]
    O[Home-server operator] -->|Local guarded operations| DB
    O -->|Future R011 backup and restore| USB[(External USB)]
    S -->|Future R008 private video reference| Y[YouTube]
    S -->|Future R010 Markdown download| M[Obsidian]
```

## Component / runtime inventory
| Component | Responsibility | Interface | Data owned | Trust zone | State / evidence |
|---|---|---|---|---|---|
| Trusted LAN browser | Access the local shell, later account-specific practice and grading | Same-origin HTTPS | Local transient presentation | Trusted LAN client, still untrusted requests | First-release access confirmed; R001 G03 isolated browser acceptance verified |
| Local ingress | Caddy proxy terminates browser TLS and enforces the approved ingress boundary | HTTPS with HTTP/1.1 to tracker.home.arpa on trusted IPv4/IPv6; mTLS to backend | Restricted local TLS/CA material | Proxy-specific service identity and mount | ADR-006/015 approved R001 design; G03 dual-family host and transport verified |
| Application | Bundled React/Python service with minimal R001 status and shell, subsequent domain features | Versioned JSON, browser routes, local operator commands | Application state and controlled diagnostics sent to protected host journald | Restricted backend service | R001 contracts and design in `specs/001-secure-application-foundation/`, implemented; G03 candidate verification passed |
| SQLite and host storage | Explicit initialized and versioned state; protected persistent store | Reviewed transaction and migration boundary | Installation metadata and later private domain records | App-specific encrypted host-backed store | Approved feature data model/reference profile; G03 isolated storage tests verified |
| Home-server operator | Local unlock, initialization, health and lifecycle operations | Guarded host commands, no ordinary app privileges | Protected configuration and recovery material | Trusted host operator | Confirmed local operator model; R001 G03 guarded lifecycle and recovery verified |
| YouTube | External private video playback handoff | Browser-opened reference | Provider-held videos and viewer ACL | External provider | Confirmed future R008 scope |
| Obsidian | User-managed written log handoff | Downloaded Markdown | Exported logs retained by practitioner | External local file workflow | Confirmed future R010 scope |
| External USB | Operator-managed persistence recovery | Local backup and restore workflow | Verified recovery copies | Separate protected media boundary | Confirmed future R011 scope |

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

### R002 local authentication boundary

R002 adds one student slot and one instructor slot behind the existing trusted
LAN HTTPS and private mTLS boundaries. The application uses an authenticated
SQLite account manifest and a separate app-only integrity key alongside the
existing encrypted volume. A single process holds the session registry and
reauthorizes against the account state. Server-local operator commands handle
provisioning, credential reset, activation and recovery. The host security
reviewer reads restricted journal events outside the application container.
R003 owns production style and assignment data.

The [accepted decision](adr/019-r002-local-account-and-session-security.md)
describes the controls and remaining scope. [R002 validation](../specs/002-local-accounts-authorization/validation.md)
tracks source and isolated candidate evidence.

### Foundational ADRs and R001 refinement

ADR-001 through ADR-005 carry Approved status metadata. Their own remaining-work
sections identify proposed details and unresolved questions that still need the
relevant feature decision. This architecture's approval records the application-wide
constraints. ADR-006 separately records the maintainer-approved R001 design and G02 entry; actual G03 runtime verification passed. Integration and release gates remain pending.

- [ADR-001 — Application and deployment topology](adr/001-application-topology.md)
- [ADR-002 — Local identity and style-scoped authorization](adr/002-identity-and-access.md)
- [ADR-003 — Progression calculations and curriculum revisions](adr/003-progression-and-rule-versioning.md)
- [ADR-004 — Atomic promotion, assessment retention and historical recovery](adr/004-promotion-retention-and-recovery.md)
- [ADR-005 — SQLite persistence, backup and restore](adr/005-sqlite-persistence-and-backup.md)
- [ADR-006 — R001 foundation design (Approved)](adr/006-r001-foundation-design.md)
