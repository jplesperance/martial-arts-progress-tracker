# ADR-002 — Local identity and style-scoped authorization

- Scope: application identity, privileges, and deployment trust boundaries.
- Evidence revision: `a4071ab612307f135fc0a26593857686219219bd` on `main`, with uncommitted inception documents.
- Date (UTC): 2026-12-17.
- Evidence: [requirements](../requirements.md#requirements-registry), [domain ownership](../domain-model.md#relationships-and-boundaries), [threat-model draft](../security/threat-model.md).

## Status, date and decision owner

**Approved** Date: 2026-12-17 Decision owner: Jesse Lesperance. Separate local credentials and style-scoped
instructor access are confirmed. Session design, privilege enforcement and transport security
require review and approval.

## Context and decision drivers

- APP-FR-005 and APP-SEC-001–004 require distinct student and instructor accounts,
  local sign-in, and style-scoped grading, recording access and promotion.
- APP-NFR-002 requires sign-in and app-local operations during an internet outage.
- APP-FR-015 introduces a sensitive recovery operation. Its boundary is detailed in ADR-004.
- APP-SEC-005–007 require protected exports and deliberate evidence cleanup.
- P02 and P13 of the [constitution](../../.specify/memory/constitution.md) require trusted
  server enforcement and least privilege. The single-host authentication exception is
  inapplicable to the approved two-account, network-accessible context.

## Options and tradeoffs

| Option | Security and offline fit | Operational cost | Future integration |
|---|---|---|---|
| A. App-managed local accounts and server-side sessions | Meets local password and outage requirements; app owns credential lifecycle | Small identity surface using established framework mechanisms | API can adopt new client authentication under a future decision |
| B. Dedicated local identity provider | Offline-capable with a local provider and appropriate configuration | Additional deployment, configuration, recovery and upgrade responsibilities | Common identity for additional applications |
| C. Internet-dependent identity provider | Conflicts with independent sign-in during internet failures | Outsources parts of identity operation | Useful when wider deployment changes requirements |

## Decision and rationale

Recommend option A for the first release. Use a maintained authentication and session
implementation with passwords stored as salted adaptive hashes (prefer Argon2id, subject
to framework and dependency review). Use server-side sessions with protected cookies, CSRF
protection for state-changing requests, expiry, and session revocation on logout. Establish
HTTPS and an approved trusted-certificate arrangement for home-network access. Keep account
provisioning within operator-controlled setup or administrative tooling.

Enforce authorization in the backend using the authenticated identity, account role, owned
student record, and applicable style membership. Define permissions centrally and apply them
to every protected operation, including object lookup, list queries and export.

Proposed permission baseline:

| Capability | Student | Instructor |
|---|---|---|
| Maintain a style curriculum or progression rules | Deny | Allow for assigned styles |
| Create or edit student practice logs and attach assessment links | Allow for own records | Deny by default; further editing rights require a decision |
| Read practice records relevant to grading | Allow for own records | Allow for assigned styles and the relevant student assessment; broader history access requires a decision |
| Read recordings and grades | Allow for own records | Allow for assigned styles |
| Finalize grades and confirm a promotion | Deny | Allow for assigned style and eligible operation |
| Export a practice log | Allow for own records | Deny by default; additional access requires a decision |
| Reconstruct a historical promotion after restore | Deny | Restricted recovery workflow under ADR-004 |
| Provision accounts, restore storage or replace the USB backup | Deny in app | Operator-controlled capability outside normal instructor permissions |

Confirm who assigns memberships and the instructor's access to broader student
practice history. Define the query scope for relevant practice records before the grading
interface is implemented. The app stores private
YouTube references and uses external viewer permissions as a separate trust boundary.

## Consequences and residual risks

- Authentication remains available without internet access. The operator owns credential
  recovery and local certificate maintenance.
- Stolen credentials, compromised LAN clients, and malicious or manipulated URLs remain
  threat scenarios. Review login rate limits, session expiry and link validation.
- A single human can switch between roles, but requests still execute under the permissions
  of the authenticated account. Tests require artificial unauthorized and unrelated-style
  fixtures even with only two initial accounts.
- Public deployment or Android introduces additional identity and exposure decisions.

## Rollout, rollback and verification

Complete a threat model and secure design review for the LAN, browser/API, persistent
storage, YouTube and operator boundaries before implementation. Test invalid credentials,
logout and expiry, role and object-level denial, cross-style enumeration, direct API
requests, CSRF, and internet outage sign-in. Verify the actual network and TLS configuration.
Keep credentials and raw private links out of logs and exported records. Verify that
intended YouTube viewers can access the reference through their own authorized accounts.

For identity schema changes, preserve or migrate account and membership data through
reviewed migrations. A rollback must preserve authentication and authorization controls.
Revisit the decision on a new deployment profile or authentication client.

## Related and superseded ADRs

- Depends on [ADR-001](001-application-topology.md) for application deployment.
- Governs [ADR-004](004-promotion-retention-and-recovery.md) and [ADR-005](005-sqlite-persistence-and-backup.md).
- Supersedes none.

## Evidence register

| Option | Constraint fit | Benefits | Costs / risks | Evidence |
|---|---|---|---|---|
| A | Strong | Offline operation with controlled privileges | Credential and session lifecycle ownership | [OWASP Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), [Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html), [Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) |
| B | Conditional | Centralized local identity | Additional operational dependency | APP-NFR-002 |
| C | Conflicts with offline sign-in | External identity operation | Internet dependency | APP-NFR-002 |

## Validation and remaining work

- Static repository review completed. No authentication code, network configuration or
  security tests are present in the checkout.
- Proposed owners: maintainer for access-policy decisions, operator for provisioning and TLS,
  security reviewer for control and negative-test coverage.
- Next action: approve the local session direction, resolve open permission decisions, and
  complete the threat model and secure design review for affected G02.
