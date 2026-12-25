# System-Level Threat Model

**Status:** Draft for maintainer review
**Owner:** Project maintainer (proposed)
**Draft date (UTC):** 2026-12-17
**Evidence revision:** `a4071ab612307f135fc0a26593857686219219bd` plus uncommitted planning documents
**Scope:** First-release home-network web application. Design assessment; control verification pending.

## Scope and assumptions

One practitioner operates separate local student and instructor accounts on an Ubuntu
home server. React and Python are the confirmed application stack, with SQLite and
Docker. Local workflows remain available during internet outages. YouTube holds
private videos under separate viewer permissions, Obsidian receives dated Markdown
files through manual export, and the operator backs up to a USB drive using an Ubuntu
command, preferably via cron. Public deployment, Android, in-app video hosting and
AI-assisted practice planning are deferred.

The current ADR status headings record approval (ADR-003 has a spelling error).
Their remaining-work text and architecture index still contain pending-approval
language. Details explicitly identified as open remain unresolved. No application
source, API contract, database schema, deployment configuration, feature specifications,
dependency lockfiles or CI workflows were found. This model describes intended design.
Actual network reachability and security behavior remain unverified.

Security objectives follow the [constitution](../../.specify/memory/constitution.md)
(P02, P06, P07, P08, P09 and P14), [requirements](../requirements.md#requirements-registry)
and confirmed inception decisions:

- Enforce identity, role, student ownership and style membership at the server for all
  operations, including direct object access, listings, exports and recovery.
- Maintain accurate practice counts, current qualification rules, and historical
  promotion provenance. Require instructor confirmation and acknowledgment before
  a style-rank promotion and its associated cleanup.
- Retain final passed and gate-change-superseded scores and decisions. Remove other
  weekly scores and all video references for the completed style-rank level from the
  app and subsequent backups. Older copies may retain removed evidence until replacement.
- Limit Markdown exports to practice plans, written logs and confirmed promotion notes.
- Maintain local availability during internet outages and support recovery with at most
  seven days of lost app history. Document missing evidence during historical reconstruction.

### Evidence and reference sources

The evidence referenced by ADR or APP identifier below is in these canonical files:

- [Architecture](../architecture.md), [domain model](../domain-model.md),
  [requirements and acceptance](../requirements.md#first-release-acceptance).
- [ADR-001](../adr/001-application-topology.md), [ADR-002](../adr/002-identity-and-access.md),
  [ADR-003](../adr/003-progression-and-rule-versioning.md),
  [ADR-004](../adr/004-promotion-retention-and-recovery.md),
  [ADR-005](../adr/005-sqlite-persistence-and-backup.md). These are design evidence;
  their controls have no implementation verification yet.
- [OWASP threat modeling](https://owasp.org/www-community/Threat_Modeling) and the
  installed threat-model skill's STRIDE method and fallback rubric.
- [OWASP ASVS 5.0.0](https://asvs.owasp.org/) is the proposed verification reference,
  with Level 2 recommended during secure design review. Confirm applicable control
  requirements and level with the maintainer at affected G02. The
  [Python engineering profile](../../.specify/memory/engineering-standards.md) is proposed.

## Assets and classification

The classification labels are proposals for maintainer review. Restricted assets
include secrets and sensitive assessment evidence; private assets include personal
practice records and unpublished curricula; internal assets include sanitized
operational and build records. An aggregate store or backup inherits the highest
classification of the sensitive data it contains. Access and protection in transit
and at rest must follow the approved classification.

| Asset ID | Asset | Proposed classification | Security objective | Owner |
|---|---|---|---|---|
| A-01 | Credentials, password hashes, sessions, TLS and recovery secrets | Restricted | Correct local identity, confidentiality, expiry and revocation | Operator |
| A-02 | Accounts, roles and style memberships | Private; high integrity | Authorized provisioning and scoped access | Operator |
| A-03 | Curricula, templates, rule revisions and form requirements | Private; high integrity | Authorized revision and preserved historical criteria | Style instructor |
| A-04 | Plans, logs, repetitions and progress | Private; high integrity | Accurate counts and restricted record access | Student; app for calculations |
| A-05 | Weekly grades, gate decisions and private video references | Restricted | Student and applicable style instructors; scoped cleanup | Student and style instructor |
| A-06 | Passed and superseded scores, promotion provenance and recovery evidence gaps | Restricted | Accurate attained rank and retained supporting history | Confirming instructor |
| A-07 | Hosted full-session video | Restricted, provider-held | Intended viewer sharing | YouTube video owner |
| A-08 | Markdown exports and promotion notes | Private | Authorized export content and independent retention | Student |
| A-09 | SQLite data, journals, staging and USB backups | Restricted | Transactional integrity, confidentiality and recovery | Operator |
| A-10 | Application/backup logs and configuration | Internal, with secrets restricted | Accountability and protected sanitized diagnostics | Operator |
| A-11 | Source, dependencies, build and release artifacts | Internal, build secrets restricted | Provenance and authorized candidate release | Maintainer |

## Actors and attacker assumptions

- E-01 student, E-02 instructor, E-03 Ubuntu operator, E-04 developer/release
  maintainer. These are distinct authorization contexts even for the same individual.
- LAN clients are untrusted. Attackers could send direct requests, manipulate IDs and
  submissions, induce cross-origin requests, or use stolen local credentials. Authenticated
  users could attempt actions beyond their roles or manipulate progression evidence.
- Compromised operators, stolen backup media and malicious contributors or external
  dependencies are included. Actual off-LAN reachability remains unknown.
- E-05 YouTube controls the recording and viewer permissions. E-06 represents external
  package and image sources. Provider and supply-chain trust remain separate.
- A single human controls both app accounts and the host, which limits independent
  corroboration of grades and reconstructed promotions.

## Components and trust zones

| ID | Component/entity | Zone and responsibility | Source |
|---|---|---|---|
| C-01 | Computer/browser and React UI | Z-01 client/LAN, untrusted requests | ADR-001/002 |
| C-02 | HTTPS ingress | Z-02 server network boundary; TLS/proxy configuration open | ADR-001/002 |
| C-03 | Python API and domain modules | Z-03 application; trusted authorization, validation, progression and export | ADR-001–004 |
| D-01 | SQLite database and journals | Z-04 host-backed persistent storage | ADR-005 |
| C-04 | Ubuntu administrative/backup/restore command | Z-05 host control plane | ADR-002/004/005 |
| D-02 | App and backup logs | Z-05 protected operator diagnostics | ADR-002/005 |
| D-03 | External USB storage | Z-06 removable backup media | ADR-005 |
| E-05 | YouTube | Z-07 external recording provider | APP-SEC-002 |
| D-04 | Downloaded Markdown and Obsidian vault | Z-08 user-managed file storage | APP-SEC-005 |
| C-05 | Build/CI environment | Z-09 development and release | P07/P14 |
| E-06 | Package and image sources | Z-10 external supply chain | P07 |

## Data-flow diagram

The DFD below is a candidate based on the ADRs. F-18 (operator recovery activation),
TLS termination and CI execution need concrete designs. The app serves local assets and
opens YouTube references in the user's browser. The application does not host video or
manage YouTube credentials.

```mermaid
flowchart LR
    subgraph Z01["Z-01 Client and LAN"]
        E01["E-01 Student"] --> C01["C-01 Browser / React"]
        E02["E-02 Instructor"] --> C01
    end
    subgraph Z02["Z-02 Ingress"]
        C02["C-02 HTTPS ingress"]
    end
    subgraph Z03["Z-03 Application"]
        C03["C-03 Python API and domain modules"]
    end
    subgraph Z04["Z-04 Persistent data"]
        D01[("D-01 SQLite and journals")]
    end
    subgraph Z05["Z-05 Host administration"]
        E03["E-03 Operator"]
        C04["C-04 Operator CLI"]
        D02[("D-02 Logs")]
    end
    subgraph Z06["Z-06 USB media"]
        D03[("D-03 Backup")]
    end
    subgraph Z07["Z-07 External video"]
        E05["E-05 YouTube"]
    end
    subgraph Z08["Z-08 Export storage"]
        D04[("D-04 Markdown / Obsidian")]
    end
    subgraph Z09["Z-09 Build and release"]
        E04["E-04 Maintainer"]
        C05["C-05 Build / CI"]
    end
    subgraph Z10["Z-10 External sources"]
        E06["E-06 Package and image sources"]
    end
    C01 -->|"F-01 HTTPS request"| C02
    C02 -->|"F-02 forwarded request"| C03
    C03 -->|"F-03 service response"| C02
    C02 -->|"F-04 HTTPS response"| C01
    C03 -->|"F-05 query / write"| D01
    D01 -->|"F-06 data / result"| C03
    C01 -->|"F-07 video navigation"| E05
    E05 -->|"F-08 playback"| C01
    C01 -->|"F-09 manual file handoff"| D04
    E03 -->|"F-10 administrative command"| C04
    D01 -->|"F-11 snapshot"| C04
    C04 -->|"F-12 staged backup"| D03
    D03 -->|"F-13 selected restore"| C04
    C04 -->|"F-14 restore data"| D01
    C03 -->|"F-15 app events"| D02
    C04 -->|"F-16 operator events"| D02
    D02 -->|"F-17 log read"| E03
    C04 -->|"F-18 recovery activation"| C03
    E04 -->|"F-19 release input"| C05
    E06 -->|"F-20 dependencies / images"| C05
    C05 -->|"F-21 approved artifact"| C04
```

### Flow inventory

| ID | Source | Destination | Data / protocol | Identity/boundary | Protection or gap |
|---|---|---|---|---|---|
| F-01 | C-01 | C-02 | HTTPS login, cookies, API requests | Student/instructor, Z-01 to Z-02 | TLS, local auth, CSRF; network scope open |
| F-02 | C-02 | C-03 | Forwarded API request and session context | Ingress to service, Z-02 to Z-03 | Backend authorization for each operation; proxy trust/transport open |
| F-03 | C-03 | C-02 | UI, response, private projections, export | App output, Z-03 to Z-02 | Scoped results, safe encoding and cache policy |
| F-04 | C-02 | C-01 | HTTPS response and cookie/download | Authenticated client, Z-02 to Z-01 | Protected cookies and restricted content |
| F-05 | C-03 | D-01 | SQLite queries and transactional writes | App service, Z-03 to Z-04 | Safe bindings, scopes, constraints, file access |
| F-06 | D-01 | C-03 | Credentials verifier, records and results | App service, Z-04 to Z-03 | Scoped query and safe error handling |
| F-07 | C-01 | E-05 | HTTPS video navigation | Separate YouTube identity, Z-01 to Z-07 | Valid video URL, provider sharing |
| F-08 | E-05 | C-01 | HTTPS private video playback | Provider viewer, Z-07 to Z-01 | Separate video ACL; no media handled by app |
| F-09 | C-01 | D-04 | Local dated Markdown file | Student manual placement, Z-01 to Z-08 | Allowlisted export fields, free-text policy open |
| F-10 | E-03 | C-04 | Local commands, config and secrets | Host operator, Z-05 | Operator authorization and least privilege |
| F-11 | D-01 | C-04 | Consistent database snapshot | Backup process, Z-04 to Z-05 | Authorized source, staging protection |
| F-12 | C-04 | D-03 | Verified staged backup and metadata | Operator process, Z-05 to Z-06 | Verify destination and replacement, protection open |
| F-13 | D-03 | C-04 | Selected restore copy and metadata | Authorized operator, Z-06 to Z-05 | Integrity, provenance and schema compatibility |
| F-14 | C-04 | D-01 | Restore/migration and account state | Host operator, Z-05 to Z-04 | Controlled restore, reconcile privileges and retention |
| F-15 | C-03 | D-02 | Sanitized app/security events | App service, Z-03 to Z-05 | Protected event records; no raw secrets, notes or grade payloads |
| F-16 | C-04 | D-02 | Backup/restore results and events | Operator process, Z-05 | Sanitized outcome, timestamps and snapshot identity |
| F-17 | D-02 | E-03 | Operator log review | Authorized operator, Z-05 | Restricted access, retention and review cadence open |
| F-18 | C-04 | C-03 | Recovery activation and closure | Operator context, Z-05 to Z-03 | Scoped, expiring, replay-resistant local control interface open |
| F-19 | E-04 | C-05 | Source and candidate input | Maintainer/CI identity, Z-09 | Reviewed PR and controlled pipeline credentials |
| F-20 | E-06 | C-05 | Dependency and base image pull | Build identity, Z-10 to Z-09 | Verified sources, lock/digest and candidate audit |
| F-21 | C-05 | C-04 | Release artifact and provenance | Authorized release/host operator, Z-09 to Z-05 | Verify candidate identity and gate evidence |

## Threat register (STRIDE and abuse cases)

No approved project risk rubric was found. Use the threat-model skill's fallback
rubric. Likelihood (L): 1 rare prerequisites, 2 plausible, 3 readily reachable.
Impact (I): 1 limited/reversible, 2 material/bounded, 3 major security, data or
business-integrity impact. L×I: 1–2 Low, 3–4 Medium, 6 High, 9 Critical. Missing
information is Unknown. All current ratings are estimated pre-control exposures in the
intended system; no security behavior is verified. Target ratings are conditional on
effective implementation and verification. They do not lower current residual risk.
Confidence is Medium for a clear intended flow and Low for unconfirmed infrastructure
or physical-access assumptions. STRIDE: S spoofing, T tampering, R repudiation,
I disclosure, D denial of service, E elevation of privilege. Business and Privacy
identify additional domain-specific abuse. All dispositions remain open.

| ID | Flow / asset | Category | Scenario (actor + prerequisite + action + impact) | Design evidence | L | I | Current risk | Proposed control summary | Conditional target risk | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TH-001 | F-01–02, F-04 / A-01, A-04–06 | S/I/E | Off-LAN or compromised LAN client reaches unintended published port or bypasses ingress to intercept or invoke protected operations. | ADR-001/002; APP-NFR-001 | Unknown | 3 | Unknown | Restrict actual routing and published addresses, trusted HTTPS, protect backend port. | 1×3 Medium | Low |
| TH-002 | F-01, F-10 / A-01 | S/E | LAN attacker with a known username guesses password or abuses reset to obtain instructor privileges. | ADR-002; APP-SEC-004 | 2 | 3 | High (6) | Local adaptive salted hash, throttle sign-in, operator-controlled account reset. | 1×3 Medium | Medium |
| TH-003 | F-01–06 / A-01–02 | S/E | An attacker possesses a stolen or fixed session identifier and replays it to access instructor operations. | ADR-002 | 2 | 3 | High (6) | Protected cookies, session rotation, expiry, revocation and per-request scope checks. | 1×3 Medium | Medium |
| TH-004 | F-01–06 / A-03–06, A-08 | I/E | Student or unrelated-style instructor manipulates IDs, list filters or export selectors to access or alter someone else's record. | ADR-002; APP-SEC-001–005 | 3 | 3 | Critical (9) | Deny by default; object, owner and role/style scopes on reads, writes, lists and exports. | 1×3 Medium | Medium |
| TH-005 | F-01–06, F-10 / A-02, A-06 | T/E | Authenticated student supplies role, style, rank or ownership fields to grant privileges or fabricate rank. | ADR-002/003 | 2 | 3 | High (6) | Derive identity and privilege on server, strict editable fields and operator-only provisioning. | 1×3 Medium | Medium |
| TH-006 | F-01–04 / A-03–06 | T/E | Malicious site induces signed-in instructor's browser to submit a rule edit, grade or promotion. | ADR-002/004; APP-SEC-007 | 2 | 3 | High (6) | CSRF, origin and cookie controls, deliberate confirmation, safe-method semantics. | 1×3 Medium | Medium |
| TH-007 | F-01–06, F-09 / A-04–06, A-08 | T/I/E | Caller submits malicious markup in a name, note or recovery record that executes in a privileged browser or export and steals data/authority. | P02; ADR-001/002 | 2 | 3 | High (6) | Treat text as data, context-aware encoding, safe Markdown handling and restrictive browser policy. | 1×3 Medium | Medium |
| TH-008 | F-01–06 / A-03–06, A-09 | T/I | Authenticated client sends injection-shaped values, malformed scores, or unbounded counts to alter or disclose records. | P02; ADR-003/005; APP-FR-010 | 3 | 3 | Critical (9) | Typed range/shape validation, SQL bindings, safe errors and database constraints. | 1×3 Medium | Medium |
| TH-009 | F-01–06 / A-04, A-06 | Business/T | Student duplicates, backdates or edits practice to inflate repetitions or reuse previous-level repetitions. | ADR-003; APP-FR-003–004/009/011/014 | 3 | 3 | Critical (9) | Approved period/edit semantics, stable session IDs, duplicate protection and separate server-derived counts. | 1×3 Medium | Medium |
| TH-010 | F-01–06 / A-03, A-05–06 | Business/T | Caller tries to advance using draft grades, stale gates, joined assessments or a video reference changed after review. | ADR-003/004; APP-FR-008/010–012 | 2 | 3 | High (6) | Bind finalization to current criteria and reviewed video; require one finalized complete current assessment; invalidate changed evidence. | 1×3 Medium | Medium |
| TH-011 | F-01–06 / A-05–06, A-09 | T/D/Business | Instructor repeats a stale confirmation or app fails mid-transaction; rank changes without corresponding retention cleanup or unrelated data is deleted. | ADR-004; APP-SEC-003/006–007 | 2 | 3 | High (6) | Bind acknowledgment to exact preview, recheck authorization/inputs and commit promotion/evidence/cleanup atomically. | 1×3 Medium | Medium |
| TH-012 | F-01–06, F-10, F-18 / A-06 | E/R/Business | Instructor with access to unbounded recovery mode invents a never-earned promotion or repeats a reconstruction to bypass qualification. | ADR-004; APP-FR-015 | 3 | 3 | Critical (9) | Operator-authorized restore-bound context, expiry and closure, instructor scope, history and duplicate checks. | 1×3 Medium | Medium |
| TH-013 | F-13–14, F-18 / A-01–02 | S/E | Operator restores obsolete snapshot containing revoked sessions, roles or old credentials; attacker regains access. | ADR-002/004/005 | 2 | 3 | High (6) | Invalidate restored sessions; reconcile active accounts and memberships before normal access. | 1×3 Medium | Medium |
| TH-014 | F-13–14, F-18 / A-05–06 | I/T/Privacy | Pre-promotion restore revives deleted scores/links or permits new promotion masquerading as historical recovery. | ADR-004/005; APP-FR-015 | 2 | 3 | High (6) | Reconcile known newer promotions and cleanup before normal operation; retain explicit evidence gaps. | 1×3 Medium | Medium |
| TH-015 | F-07–08 / A-05, A-07 | I/Privacy | Video owner misconfigures visibility or viewer list, permitting an unintended viewer despite app ACL. | APP-SEC-002; ADR-002 | 2 | 3 | High (6) | Owner checks private setting and intended viewers, test separately; drafts when inaccessible. | 2×3 High | Medium |
| TH-016 | F-01–08 / A-01, A-07 | S/I/E | Caller submits malicious redirect or internal URL to induce phishing or a backend request if fetching is added. | ADR-001/002; APP-FR-008 | 2 | 3 | High (6) | Canonical expected HTTPS YouTube video references, browser-only navigation, no backend fetch. | 1×3 Medium | Medium |
| TH-017 | F-03–04, F-09 / A-04–06, A-08 | I/Privacy | Authorized export includes private assessment fields or link/score intentionally pasted into free-text notes and copies it outside app retention. | APP-SEC-005; ADR-001/002 | 2 | 3 | High (6) | Allowlisted export projection, ownership checks, safe names/content, agreed free-text policy. | Unknown until policy settled | Medium |
| TH-018 | F-05–06, F-11–14 / A-01, A-05–06, A-09 | I | Physical attacker steals USB or reads host volume and obtains credential hashes, practice and assessment history. | ADR-005; P02/P08 | 2 | 3 | High (6) | Approve classification, at-rest protection and key recovery, restricted host/service/media access. | 1×3 Medium | Low |
| TH-019 | F-11–14 / A-09 | T/D | Missing/full USB, interrupted write or substituted backup corrupts snapshot or replaces previous usable copy. | ADR-005; APP-NFR-004/006 | 2 | 3 | High (6) | Check destination/mount, stage consistent copy, validate integrity/provenance before durable replacement and restore. | 1×3 Medium | Medium |
| TH-020 | F-10–12, F-16–17 / A-09–10 | D | Backup schedule fails and operator misses logged outcome; later host failure exceeds seven-day history-loss tolerance. | ADR-005; APP-NFR-004/006 | 2 | 3 | High (6) | Log attempts and last successful snapshot, schedule/review cadence, rehearse restore. | 2×3 High until monitoring evidence | Medium |
| TH-021 | F-04–06, F-09, F-11–16 / A-05, A-08–10 | I/Privacy | Post-promotion removed values remain in caches, journals, logs, staging or new backup and can be exposed later. | ADR-004/005; APP-SEC-006 | 2 | 3 | High (6) | Scoped deletion, protected cache/log policy, compact verified copy and approved sanitization procedure. | 1×3 Medium if scope verified | Medium |
| TH-022 | F-01–06, F-11–12 / A-04, A-09 | D | LAN caller sends excessive inputs/requests or writes contend with backup, exhausting resources and preventing practice saves. | ADR-001/005; P09/P10 | 2 | 3 | High (6) | Bound requests, queries, retries, work and timeouts; short writes and disk/error checks. | 1×3 Medium | Medium |
| TH-023 | F-19–21 / A-01, A-09, A-11 | T/E/I | Compromised dependency, source contributor or CI supplies altered code/image that leaks secrets or changes grading. | ADR-001; P07/P14 | 2 | 3 | High (6) | Reviewed changes, verified sources, pinned locks/digests, CI isolation, scoped credentials and fresh candidate audits. | 1×3 Medium | Low |
| TH-024 | F-05, F-10, F-18, F-21 / A-01, A-09–11 | E/T/I | Compromised privileged service or exposed host/Docker control interface provides wider file, backup or deployment access. | ADR-001/002/005 | Unknown | 3 | Unknown | Minimal runtime privileges/mounts, no unnecessary Docker socket access, restricted host admin. | 1×3 Medium under verified host assumptions | Low |
| TH-025 | F-15–18 / A-06, A-10 | R/I/T | Privileged actor changes rank, grades or recovery then denies activity or tampers with logs; diagnostic payload copies could leak protected records. | P02/P09; ADR-004/005 | 2 | 3 | High (6) | Protected sanitized security events, actor/time/action/outcome and record or recovery identity; retention scope. | 1×3 Medium; operator trust remains | Medium |
| TH-026 | F-10–14, F-19–21 / A-03–06, A-09 | T/D | Operator runs incompatible migration or wrong deployment/restore artifact, losing history or corrupting access and qualification semantics. | ADR-005; P08/P14 | 2 | 3 | High (6) | Versioned reviewed migrations, known candidate/schema, pre-change recovery copy, tested upgrade and compatible recovery. | 1×3 Medium | Medium |
| TH-027 | F-01–04, F-07–08 / A-01, A-04 | D | Internet outage or provider failure blocks local authentication, UI assets or logging if a runtime internet dependency is introduced. | ADR-001/002; APP-NFR-002 | 2 | 2 | Medium (4) | Package assets locally, local authentication, isolate external video and preserve drafts. | 1×2 Low | Medium |

## Control and verification traceability

Proposed preventive, detective and recovery controls are mapped below. All tests are NOT RUN. APP IDs refer to the existing [requirements registry](../requirements.md#requirements-registry); link these threats to feature task IDs when tasks exist. No product requirement or acceptance approval is implied by a recommendation.

| Threat | Requirements / policy | Proposed control | Owner role | Negative test / expected outcome |
| --- | --- | --- | --- | --- |
| TH-001 | APP-NFR-001–002; APP-SEC-004; P02/P14 | Approved TLS/ingress and proxy trust configuration; check IPv4/IPv6 and control exposure. | Operator / reviewer | Attempt access from unauthorized LAN segment and external IPv4/IPv6 to UI and backend. Denied; intended LAN works over trusted HTTPS. |
| TH-002 | APP-FR-005; APP-SEC-004; P02 | Maintained authentication with configured abuse limits, protected reset, secret-safe provisioning and sanitized failure logging. | Maintainer | Repeated invalid credentials trigger configured throttle; invalid/reset requests disclose no sensitive account data and cannot assign roles. Verify provisioning credentials are absent from logs and command arguments exposed to unauthorized identities. |
| TH-003 | APP-SEC-004; P02 | Server-managed sessions, Secure/HttpOnly and appropriate SameSite attributes, expiry and revocation. | Maintainer | Reuse fixed, expired or logged-out session. Backend denies all protected operations. |
| TH-004 | APP-FR-006/008/015; APP-SEC-001–005; P02 | Complete permission matrix, scoped data access and centralized authorization checks. | Maintainer / reviewer | Run direct object/list/export requests with student and unrelated-style synthetic identities. No unauthorized data or writes. |
| TH-005 | APP-SEC-003–004; P02 | Approved provisioning, allowlisted input and logged membership changes. | Operator / maintainer | Send role and rank overrides to normal endpoints. Deny, preserve account privileges and attained rank. |
| TH-006 | APP-SEC-001/003/004/007; P02 | Enforce CSRF and origin checks for unsafe requests at the backend. | Maintainer | Send cross-origin unsafe request using a signed-in browser. No mutation without valid authorization and CSRF evidence. |
| TH-007 | APP-FR-007–009; APP-SEC-005; P02 | Validate and encode untrusted data; approve rich content policy and Content Security Policy. | Maintainer | Store script-like text and malicious markup. Log, dashboard and export do not execute code or introduce unsafe active content. |
| TH-008 | APP-FR-003–004/009–010; P02/P08 | Bound queries and enforce approved lengths, numeric limits and relational constraints. | Maintainer | Submit SQL injection-shaped input, invalid score, negative/excessive count and invalid IDs. Reject safely with unchanged data. |
| TH-009 | APP-FR-003–004/009/011/014; P08 | Per-form periods, distinct full-form and section/refinement counts, explicit correction and attribution rules. | Instructor / maintainer | Duplicate log, edit at advancement boundary and backdate record. No duplicate/cross-form credit or earlier-level reuse; retain history. |
| TH-010 | APP-FR-008/010–012; APP-SEC-003 | Versioned gates and assessment identity; review status and revision-aware eligibility. | Instructor / maintainer | Change gate or reviewed link, combine partial weekly results, or use a draft. Readiness fails until one current qualifying final assessment. |
| TH-011 | APP-FR-004/011; APP-SEC-003/006–007; P08 | Concurrency protection, uniqueness and transaction rollback; sanitized confirmation event. | Maintainer | Cancel, replay, submit stale preview or inject DB failure during cleanup. No partial/duplicate promotion or unrelated deletion. |
| TH-012 | APP-FR-015; APP-SEC-003; P02/P08 | Design scoped recovery activation, supported eligible history and actor/evidence provenance; explicitly mark gap. | Operator / maintainer / reviewer | Recover without restore, as student/unrelated instructor, after closure or for invented/out-of-window rank. Deny; valid reconstruction is marked recovered and cannot qualify a new promotion. |
| TH-013 | APP-SEC-004; APP-NFR-004; P02 | Protected restore reconciliation and current security-policy checks. | Operator / maintainer | Restore snapshot with an old token or revoked instructor. Old token fails; privileges require reconciled authorization. |
| TH-014 | APP-FR-015; APP-SEC-006; P08 | Controlled reconciliation and retention in recovery context. | Operator / instructor | Restore pre-promotion state, reconstruct known attained rank and disclose unavailable assessment evidence. Remove completed-level obsolete data; other levels intact. |
| TH-015 | APP-SEC-002; APP-FR-008 | Provider sharing responsibility and explicit authorized review evidence. | Video owner / instructor | Use authorized synthetic test video. Intended viewer can view; unrelated account denied. Missing review allows draft only. |
| TH-016 | APP-FR-008; APP-NFR-002; P02 | URL parser/allowlist, safe link rendering and verified runtime egress behavior. | Maintainer | Submit non-HTTPS, spoofed host, userinfo, loopback and script URLs. Reject invalid link and observe no backend request to target. |
| TH-017 | APP-FR-007; APP-SEC-002/005 | Define protected export scope and owner-approved handling of intentionally pasted private evidence. | Maintainer / student | Export fixture with private grade and link fields. No such fields emitted; independently test agreed free-text policy. |
| TH-018 | APP-SEC-002/004/006; P02/P08 | Restrict filesystem access, protect encryption keys separately and stage backup privately. | Operator / reviewer | Unauthorized OS identity cannot read database/backup; removed USB protection meets approved policy and authorized restore succeeds. |
| TH-019 | APP-NFR-004/006; APP-SEC-006 | Preserve last usable copy on failure and authorize restore with integrity verification against protected provenance or manifest evidence. | Operator / maintainer | Unmount/fill USB, interrupt copy or supply incompatible/tampered backup. Log failure, preserve valid copy and reject invalid restore. |
| TH-020 | APP-NFR-004/006; P09 | Record last verified success and use operator-reviewed log; define acceptable frequency. | Operator | Miss or fail a scheduled run. Log exposes failure and last success; age greater than seven days fails recovery target. |
| TH-021 | APP-SEC-005–006; P02/P08 | Keep final and superseded scores; remove other scores and all links, prevent copies in logs/exports/new backups. | Maintainer / operator | Promote a seeded level, inspect records, synthetic replacement DB, logs and exports. Only intended evidence remains; no removed references. |
| TH-022 | APP-NFR-001–004; P09/P10 | Configure and test meaningful limits, safe error behavior and recovery. | Maintainer / operator | Submit oversized/rapid requests and simulate write contention and low disk. Bound or reject work, preserve existing data and recover. |
| TH-023 | P07/P14; G04/G05 | Fail-closed pipeline, audit affected resolved graphs freshly at dependency-change integration and all applicable graphs freshly at release, including Python, frontend, tooling and artifact dependencies with applicable SBOM/provenance. | Maintainer / release reviewer | Supply inconsistent lock, incomplete audit or missing candidate provenance in test pipeline. Required checks fail; release blocked. |
| TH-024 | APP-NFR-005; P02/P14 | Non-root app service, explicit mount policy and host control-plane access review. | Operator / reviewer | From service context attempt unauthorized host/Docker control, backup and secret reads. Denied; inspect actual privileges and mounts. |
| TH-025 | APP-NFR-006; APP-SEC-007; P02/P09 | Audit meaningful security events and protect log access without raw grades, links, credentials or notes. | Maintainer / operator | Try log access with unauthorized identity; execute promotion, invalid login, backup failure and recovery; required events present without sensitive payloads. |
| TH-026 | APP-NFR-004–005; P08/P14 | Check schema compatibility and artifact identity, exercise migration and rollback or forward recovery. | Maintainer / release reviewer | Upgrade a supported prior schema then inject incompatible/failed migration or restore. Preserve recoverable data and gate the incompatible candidate. |
| TH-027 | APP-NFR-002; APP-FR-008; P09 | Local assets and credentials, bounded external dependency handling and local assessment drafts. | Maintainer / operator | Simulate internet loss while retaining LAN. Both accounts sign in and use planning, logging, progress, export and app-local assessments; grades await video review. |

## Mitigation and residual risk

Security control references considered:

- [OWASP Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
  and [Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html)
  for per-request and object-scoped control placement, session protection and revocation.
- [Docker port publishing](https://docs.docker.com/engine/network/port-publishing/) for
  explicit published-interface and IPv4/IPv6 reachability verification.
- [SQLite VACUUM](https://www.sqlite.org/lang_vacuum.html) for the proposed consistent
  compact backup, with active storage, journals and temporary media evaluated separately.
- [YouTube private sharing](https://support.google.com/youtube/answer/157177?hl=en)
  for the separate viewer ACL and provider trust boundary.

### Outstanding decisions and prioritized design blockers

| Decision | Threats | Proposed owner | Required disposition |
|---|---|---|---|
| TM-D01: LAN ingress, TLS, local credential provisioning and proxy trust | TH-001–003, TH-006 | Operator / maintainer | Approved deployment profile and verification criteria before affected G02. |
| TM-D02: role and style matrix, membership administration, grading history access, draft visibility and export privileges | TH-004–006, TH-017 | Maintainer / instructor | Define applicable operations and object scope before affected G02. |
| TM-D03: form confirmation, period attribution, backdated/corrected logs, gate and reviewed-video revision, acknowledgment scope | TH-009–011 | Instructor / maintainer | Confirm business semantics and transaction design before affected G02. |
| TM-D04: operator-authorized recovery context, eligible historical window, reconciliation and provenance | TH-012–014 | Operator / maintainer / reviewer | Approve recovery authorization and validation before recovery implementation. |
| TM-D05: classification, at-rest/key protection, active/transient storage sanitization and intentional free-text export handling | TH-007, TH-017–019, TH-021, TH-024–025 | Maintainer / operator | Approve applicable data protection controls before affected G02 and verify before integration/release. |
| TM-D06: backup cadence, log review, media replacement and compatible restore | TH-019–021, TH-026 | Operator | Define measurement of seven-day loss target, verify failure and recovery before release. |
| TM-D07: limits, offline dependency policy, diagnostic details, event-log retention and incident/recovery operation | TH-022, TH-025, TH-027 | Maintainer / operator | Define scope, measurable limits and response procedure before affected G02. |
| TM-D08: ASVS applicability, engineering profile, framework/runtime and CI candidate evidence | TH-023–024, TH-026 | Maintainer / release reviewer | Approve design verification criteria at applicable G02; obtain fresh required evidence at G04/G05. |

The maintainer must review and authorize any permitted residual risk under the
constitution. Conditional target estimates do not establish effectiveness. Residual
considerations requiring explicit disposition include manual YouTube viewer management;
the possibility of missing backup-log review; historical reconstruction with documented
evidence gaps; and limited independent attestation when the same person controls the
server and both accounts. These are confirmed operating choices, without formal security
risk acceptance yet.

No risk has been accepted by this draft. For any constitution-permitted exception,
record owner, approval, scope, compensating controls, expiration/review date and
remediation in the appropriate project or feature validation record.

### Non-applicability rationale

- Production AI/agent/RAG/MCP risks are deferred with AI-assisted planning. P13 still
  applies to engineering use of Codex and tools.
- Public deployment, Android, app-managed video hosting and an external identity
  provider are outside first-release scope. LAN, local authentication and YouTube
  sharing threats remain applicable.
- Multi-tenant hosting is outside first-release scope. Individual record and style
  isolation still require cross-style and unrelated-student synthetic tests.

## Review triggers

New trust boundaries, privileged actions, sensitive data, identity changes, external
integrations or material deployment changes require review. Revisit on public
deployment, mobile clients, additional instructor/account arrangements or AI-assisted
planning. Link these stable threat IDs from feature specifications and validation
artifacts. Add new IDs when the actual endpoint contracts, runtime settings, schema,
data flows and deployment layout become available.

## R002 implementation delta

R002 preserves the R001 transport and storage boundary and adds local
credentials, volatile sessions, protected account-state verification, scoped
authorization, guarded account commands and host-only event review. The
[feature threat register](../../specs/002-local-accounts-authorization/security-verification.md#threat-register-and-proposed-controltest-mapping)
records the affected threats, tests and four approved local ASVS scope
dispositions. The [feature validation record](../../specs/002-local-accounts-authorization/validation.md)
tracks the candidate evidence and gate status. R003 and R011 retain ownership
of actual style membership and external restoration respectively.

## Validation and remaining work

- Static assessment. `git status --short --branch`, `git rev-parse HEAD`,
  `git worktree list` and repository inventory inspected. `git diff --check` returned 0
  before writing. No security, runtime, deployment or penetration tests were executed.
- A local read-only Python structural check completed with exit code 0. It verified
  21 diagram/inventory flow IDs, 11 asset IDs, 27 unique threats with matching controls,
  coverage of all listed flows and assets, arithmetic for current ratings, and relative
  file links. Mermaid rendering is unverified. `git diff --check` also passed after writing.
- DFD nodes, flow inventory and controls are derived from the cited working-tree
  planning documents. Actual topology and enforcement remain unverified.
- Use the threat/control links when planning affected G02 decisions and test tasks.
  Execute positive and negative security checks on identifiable candidates and preserve
  required G04/G05 audit evidence.
- Disposition: draft ready for maintainer review and feature decomposition. Mandatory
  affected implementation, integration and release gates remain pending.

R001 implements the local HTTPS and mTLS boundary under ADR-006, with the exact parser scope and HTTP/1.1 transport profile amended by ADR-008, ADR-009 and ADR-015. For current test outcomes and remaining gate evidence, see [R001 validation](../../specs/001-secure-application-foundation/validation.md).

R001 G03 control verification completed for exact source `72cf8bfb8133e5c61ca8b0ee8e14cc4d7c8ad335`, with scoped approved R001 parser, removed-disk and manual journald controls and full current dependency review. See V079–V083 in the [validation record](../../specs/001-secure-application-foundation/validation.md). The two approved scoped ASVS gaps require R002 G02 reassessment. G04 and G05 remain pending.
