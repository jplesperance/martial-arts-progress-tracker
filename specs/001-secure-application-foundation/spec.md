# Feature Specification: R001 — Secure application foundation

**Feature Branch**: `feature/001-secure-application-foundation`

**Created**: 2026-12-16

**Status**: Approved

**Input**: User description: "for R001" referring to the approved R001 feature in the
[Application Feature Roadmap](../../docs/roadmap.md#feature-registry).

**Roadmap and application requirements**: R001. This specification covers the foundation
portion of [APP-NFR-001, APP-NFR-002, APP-NFR-005 and APP-FR-013](../../docs/requirements.md#requirements-registry).
The complete first-release workflows and integrated user acceptance continue through the
other approved roadmap features.

**Scope**: Establish an installable, locally reachable application shell, durable
application-owned storage, an initial documented service interface, and a reproducible
engineering and verification baseline. This feature enables later student/instructor
accounts, curriculum, practice, assessment, promotion, export and recovery features.
Those business capabilities have their own approved roadmap scope.

## Clarifications

### Session 2026-12-16

- Q: Which devices should be permitted to open the application on your home network? → A: Any device on the trusted home LAN, excluding guest and untrusted networks and access from the internet.
- Q: Should an already installed application be able to start again while the internet is unavailable? → A: Yes. An already installed application must start or restart without internet access.
- Q: How should the application create its first empty database? → A: Require explicit one-time initialization by the server operator. Later startup fails safely if existing storage is missing.
- Q: Which desktop browsers must the application support for first-release acceptance? → A: Current desktop Firefox.
- Q: How should you find out if the application fails or becomes unavailable on your home server? → A: The operator checks local service health and diagnostic logs when needed.

- Q: Should application data on your Ubuntu server be protected against someone reading the disk after it has been physically removed? → A: Require protection against reading data from a removed disk.
- Q: After a full home-server reboot, is it acceptable for you to unlock protected application storage locally before the application becomes available? → A: Manual local unlock after a server reboot is acceptable. Normal application restarts work offline once storage is unlocked.
- Q: What is the maximum acceptable time for the application shell to become usable when you open it on the home network and the service is already ready? → A: At most 5 seconds.

### Session 2026-12-17

- Q: Which network address families must be supported on the trusted LAN? → A: Support trusted-LAN IPv4 and IPv6. Deny guest, untrusted and internet access for both address families. FR-002 remains unchanged.

## User Scenarios & Testing *(mandatory)*

All three scenarios contribute to R001 acceptance. Priorities define their delivery order
and independent verification.

### User Story 1 - Access the empty application locally (Priority: P1)

As the practitioner, I want to open the application on my computer from the home network
so I can confirm the application is available, even if internet access is interrupted. As
the home-server operator, I want to establish a fresh, secure instance ready for subsequent
features.

**Why this priority**: A functional local application is the first observable capability
and provides the starting point for the rest of the approved roadmap.

**Independent Test**: An operator starts a fresh identified foundation candidate in an
authorized test deployment matching the home-server profile. An allowed computer opens
the shell using the current stable desktop Firefox release normally and after internet
isolation. Check fresh data state and network boundaries. This test depends on the shell
and its deployment rather than later account or practice functionality.

**Acceptance Scenarios**:

1. **Given** a foundation instance explicitly initialized by the server operator in the
   approved home-network profile, **When** the practitioner opens it from an allowed
   computer using the current stable desktop Firefox release, **Then** an identifiable
   local application shell is displayed through the approved protected
   connection with an accurate empty starting state within five seconds of navigation
   when the service is already ready.
2. **Given** the instance is running and the home network remains available, **When**
   external internet access is disconnected and the shell is opened afresh, **Then**
   the same local shell becomes usable within five seconds of navigation when the
   service is already ready, without needing external resources.
   The operator can also stop and restart the installed instance while the internet
   remains unavailable, after which the shell is reachable again. After a full
   server reboot during the outage, the operator can locally unlock the protected
   storage and start the application without internet access.
3. **Given** an attempt from outside the approved network access boundary, **When**
   a source on a guest network, untrusted network or the internet requests the shell or
   exposed service interface, **Then** access is denied or the service is unreachable,
   and application data and administrative functions are unavailable to the requester.
4. **Given** an ordinary freshly initialized instance, **When** its starting state is
   examined by an authorized operator, **Then** there are zero preloaded curriculum,
   practice, assessment, promotion or earned-repetition records.

---

### User Story 2 - Preserve state across replacement (Priority: P2)

As the operator, I want application-owned data to survive routine replacement of the
running application package, so updates can be performed without losing the records
that later practice features will rely on.

**Why this priority**: Durable storage is a foundational requirement for every
progression and assessment capability.

**Independent Test**: In an isolated verification environment use one synthetic
persistence marker to exercise the approved storage lifecycle. Replace the running
application instance while preserving its configured data store. Read back the marker
and then remove the test data. Exercise missing, incompatible and unavailable storage
separately, and attempt repeated initialization of an existing store. Simulate
unauthorized access to a removed disk using isolated synthetic data.

**Acceptance Scenarios**:

1. **Given** a controlled synthetic record saved in the isolated test instance,
   **When** the operator replaces the running application package using the same
   durable data store, **Then** the record remains accessible with its original value.
2. **Given** a previously initialized instance and missing, locked, unavailable or
   incompatible storage, **When** the operator attempts to start or update the instance,
   **Then** the application either reports that it cannot operate safely or the
   lifecycle operation fails safely, preserving existing data without silently
   reinitializing it or presenting a fresh empty instance instead.
3. **Given** a fresh ordinary application instance, **When** the operator explicitly
   initializes it and R001 starts normally,
   **Then** the synthetic verification marker and any test-only facilities are absent
   from ordinary user workflows.
4. **Given** a previously initialized store containing a synthetic record, **When** the
   operator repeats the initialization procedure, **Then** the existing store and its
   record are preserved.
5. **Given** protected persistent storage with a synthetic record, **When** an
   authorized test simulates reading the removed server disk without authorized
   unlocking material, **Then** the record cannot be read using the removed disk and
   its contents alone. The authorized operator can still access the record through
   the approved local storage procedure, including after a full server reboot.

---

### User Story 3 - Produce and verify an identifiable candidate (Priority: P3)

As the project maintainer, I want documented, repeatable installation and verification
procedures so each later feature can use a common engineering baseline and I can assess
whether a candidate satisfies mandatory project quality and security requirements.

**Why this priority**: A reproducible candidate and verifiable controls are required
to maintain the integrity of later feature integrations and releases.

**Independent Test**: In a clean, authorized test environment, follow the documented
build and verification procedure using the same declared source and resolved
dependency state in two independent attempts. Inspect candidate identity, applicable
checks, interface contract evidence, and a controlled failing required check.

**Acceptance Scenarios**:

1. **Given** the same source revision, approved target environment and resolved
   dependency inputs, **When** the maintainer follows the documented procedure in two
   clean environments, **Then** both produce an identifiable candidate without
   silently changing dependency versions.
2. **Given** a candidate with an applicable mandatory check that fails, is unavailable,
   is skipped or lacks required evidence, **When** integration readiness is evaluated,
   **Then** readiness remains blocked unless a disposition is expressly permitted
   by the constitution and properly approved. A successful build alone is insufficient.
3. **Given** any interface exposed by the foundation, **When** its contract and behavior
   are compared, **Then** every operation in scope has verifiable request, response
   and failure behavior aligned with its documented contract.
4. **Given** normal and failing foundation operations, **When** an authorized
   operator checks local service health and diagnostic logs, **Then** healthy and
   unavailable states are distinguishable, including startup or storage failures, and
   actionable outcomes are available without exposing secrets or private data. Candidate
   evidence is accessible to authorized maintainers.

### Edge Cases

- A computer that is allowed on the home network must retain local access during an
  internet outage, including after an installed instance is restarted without internet
  access. A computer unable to reach the home server cannot use the shell.
- An invalid or out-of-scope network request must not expose administrative functionality
  or application data.
- Missing, locked or unavailable storage, conflicting configuration or an unsupported
  storage version must produce a documented failure status. Normal startup must not
  initialize a replacement empty store. An authorized operator can unlock storage
  locally after a full server reboot and resume operation without internet access.
- A routine replacement of the running application must preserve its configured data
  store. A true fresh instance must contain no preloaded training data.
- Interrupted or failed verification must preserve the original result. Missing
  mandatory evidence cannot count toward integration or release readiness.
- Malformed or oversized requests and resource exhaustion must be handled within
  defined bounds and produce safe failures. Concrete limits and tests will be defined
  in the feature plan.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The application MUST provide an identifiable, locally accessible initial shell that communicates the empty state to the practitioner. The current stable desktop Firefox release is the required first-release browser acceptance target. On the defined home-network test profile with the service already ready, the shell MUST become usable within five seconds of fresh navigation, both with and without internet access. (APP-NFR-001, APP-NFR-002, APP-FR-013; P10)
- **FR-002**: The application MUST support access from any device on the trusted home LAN using protected transport, without requiring individual device approval. Access to the shell and exposed service interfaces from guest networks, other untrusted networks and the internet MUST be denied or unreachable. The shell MUST expose no protected data or administrative operation to an unauthenticated requester. (APP-NFR-001; P02; TH-001)
- **FR-003**: The locally available shell MUST continue to function when external internet access is lost while the client can reach the home server. An already installed instance MUST be able to start or restart and serve the shell when the internet is unavailable and protected storage is unlocked. After a full server reboot, manual local storage unlocking by the operator is permitted and MUST work without internet access. (APP-NFR-002; TH-027)
- **FR-004**: A fresh foundation instance MUST support an explicit one-time storage initialization by the server operator, without preloaded styles, curricula, practice sessions, assessments, promotions or earned repetitions. Ordinary startup MUST omit synthetic verification data. (APP-FR-013)
- **FR-005**: Application-owned persistent data MUST be preserved during routine replacement of the running application package when the configured durable data store is retained. (APP-NFR-005; P08)
- **FR-006**: An authorized maintainer MUST have a controlled verification procedure in an isolated environment that writes, reads and removes synthetic persistence evidence. Any exposed test-only behavior MUST be unavailable in ordinary user workflows. (APP-NFR-005; P02/P08)
- **FR-007**: The foundation MUST support a documented, verifiable initial storage version and controlled storage changes. Startup of an initialized instance with missing, locked, unavailable or incompatible storage, or any failed storage operation, MUST fail safely, preserve existing recoverable state and provide an actionable status. Normal startup MUST NOT create a replacement empty store, and initialization MUST NOT overwrite an existing store. (APP-NFR-005; P08; TH-026)
- **FR-008**: Every exposed interface operation MUST have a documented contract defining applicable input, output, access expectations and failure behavior. Its implementation and contract verification MUST remain synchronized in the same change. (P06; ADR-001)
- **FR-009**: The deployment and runtime MUST apply least privilege, give application storage and administrative functions only to authorized operational contexts, keep credentials and secrets out of source, distributable artifacts and diagnostics, and provide safe outcomes for invalid inputs, resource limits and failures. Persistent application data on the server, including database journals and sensitive data in future features, MUST be protected against unauthorized reading of a physically removed server disk. Authorized local access and recovery MUST remain possible. (P02/P08/P09/P10/P14; TH-008, TH-018, TH-022, TH-024, TH-025) The maintainer-approved R001 parser behavior in [ADR-008](../../docs/adr/008-r001-caddy-parser-431.md), [ADR-009](../../docs/adr/009-r001-caddy-parser-400-501.md) and [ADR-015](../../docs/adr/015-r001-parser-scope-and-http11.md) permits omission of security/cache headers only for the enumerated pre-routing Caddy 400/417/431/501/505 responses and fixed plaintext HTTPS-port diagnostic. Require fixed bounded generic plaintext, the approved empty 417 response or safe connection denial, connection closure, no upstream forwarding or state change, and required headers on all routed responses. Browser ingress uses HTTPS with HTTP/1.1.
- **FR-010**: The project MUST provide documented instructions for reproducible candidate preparation, startup, verification, stop and routine replacement in the approved target environment. The procedure MUST use controlled resolved dependencies and identify the source, dependency state and resulting artifact where applicable. (APP-NFR-005; P07/P14; TH-023)
- **FR-011**: The project MUST establish automated applicable quality, functional, integration and security verification with documented commands, scopes, pass criteria and revision-linked evidence. Required checks MUST prevent integration readiness when mandatory evidence is absent, failed or inconclusive, subject only to expressly permitted approved dispositions. (P04/P05/P07/P14; G02–G04)
- **FR-012**: Dependency changes MUST receive a fresh vulnerability audit of the actual merge candidate's affected resolved graphs at integration. Every release MUST receive a fresh audit of all applicable resolved release graphs, even if dependencies are unchanged. Scope MUST include applicable runtime, build, development and tooling dependencies, transitive and platform-specific resolutions, and deployable artifact dependencies. Evidence MUST identify the candidate revision, lockfile or artifact digests, scope, target environment, tool and version, date, findings, coverage gaps and dispositions. Required audits MUST use approved current vulnerability data and be rerun if the candidate's resolved state changes. Failed or incomplete audits MUST block the gate until the required evidence is complete. (P07; G04/G05; TH-023)
- **FR-013**: The foundation MUST provide local service health and readiness information and actionable, appropriately sanitized diagnostic logs for startup, storage access and material failure conditions. The server operator MUST be able to check service health and logs on demand, including when the application is unavailable. Diagnostic and verification evidence MUST be available only to appropriate operating or review roles. (P02/P09; TH-022, TH-025, TH-026)

**Non-functional requirement traceability**: Local availability and shell latency
(FR-001–003), durability and safe storage lifecycle (FR-005–007), secure and consistent
interfaces and at-rest protection (FR-008–009),
reproducibility and engineering assurance (FR-010–012), and safe observability
(FR-013) identify the foundation's quality attributes and verification obligations.

### Key Entities *(include if feature involves data)*

- **Application instance**: A locally reachable running instance identified by its
  deployed version and startup/availability status, using its approved persistent store.
- **Persistent application state**: Application-owned stored information with a
  documented schema/version identity and a lifecycle independent of routine replacement
  of the running application. The operator explicitly initializes the empty starting state.
- **Controlled persistence evidence**: One synthetic test record and its value for
  isolated save, reload, replacement and removal verification; retained only where
  appropriate for sanitized test evidence.
- **Candidate and validation record**: Identification of the evaluated source revision,
  dependency state, artifact and environment, with applicable check scope, outcome,
  evidence, findings and dispositions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the defined home-network test environment, the foundation shell opens
  successfully from an allowed computer using the current stable desktop Firefox release
  both normally and after external internet access is disabled and the shell is loaded
  afresh, including after the installed instance is stopped and restarted while
  disconnected from the internet and after a server reboot followed by authorized
  local storage unlock while the internet is unavailable. When the service is already
  ready, each tested fresh navigation reaches the usable empty shell within five
  seconds, measured from navigation start to display of the identifiable empty state.
  Access attempts from guest or other untrusted networks and the internet to the shell and exposed
  service interfaces are denied or unreachable, with no application data or
  administrative capability exposed.
  (FR-001–003, FR-009)
- **SC-002**: After explicit one-time operator initialization, a fresh ordinary instance
  has zero preloaded curriculum, practice, assessment, promotion or earned-repetition
  records and zero synthetic verification records. (FR-004, FR-006)
- **SC-003**: One controlled synthetic record survives replacement of the running
  application in the isolated validation environment with its value intact. A
  controlled missing, locked, unavailable or incompatible storage operation preserves its
  existing recoverable state, reports an identifiable failure, and creates no replacement
  empty store. A repeated initialization attempt cannot overwrite the existing store.
  In an authorized isolated test, a synthetic record cannot be read from the removed-disk
  test representation using its contents alone, and authorized local storage unlock
  and access recover the original record after a server reboot without internet access.
  (FR-005–007, FR-009, FR-013)
- **SC-004**: Two independent clean candidate preparations using the same approved
  source and resolved inputs succeed with the expected dependency state and each
  candidate's identity can be traced. (FR-010)
- **SC-005**: Every exposed interface operation has corresponding documented
  acceptance behavior, including applicable invalid input, denial and error cases.
  All required contract checks for the evaluated revision pass. (FR-008–009)
- **SC-006**: All applicable required integration checks have actual candidate-linked
  evidence and a disposition consistent with the constitution. Controlled failure or
  missing-evidence scenarios prevent a passing mandatory gate. Fresh audits exist at
  the required integration and release decisions. The operator can distinguish a
  healthy instance from a simulated startup or storage failure using local service
  health information and sanitized, actionable diagnostic logs. Release evidence
  remains pending until a release candidate is evaluated. (FR-010–013)

## Assumptions

- The approved stack, home-server and packaging constraints are maintained in
  [ADR-001](../../docs/adr/001-application-topology.md) and
  [ADR-005](../../docs/adr/005-sqlite-persistence-and-backup.md); local access and identity
  boundaries are in [ADR-002](../../docs/adr/002-identity-and-access.md). R001 shall not
  introduce account-free access to protected application operations. R002 implements
  the distinct student/instructor identity and authentication journeys.
- R001 has no hard prerequisite feature. The approved roadmap and architectural
  constraints are its planning inputs. The approved planning documents are present
  in the shared working tree at base revision `a4071ab612307f135fc0a26593857686219219bd`;
  they are still uncommitted at specification creation. Preserve those decisions
  and record their revision or working-tree evidence in planning and integration.
- The offline startup requirement applies to an already installed instance with its
  necessary local artifacts and configuration. Manual local unlocking of protected
  storage after a full server reboot is acceptable. Ordinary application restarts
  with unlocked storage must continue to work offline. Initial candidate preparation
  and installation may require external dependency sources.
- A synthetic isolated test fixture establishes storage durability without requiring
  actual practice data, curriculum, grading, history import or backup/recovery
  implementation. User-facing domain workflows and operator USB recovery remain
  separately scoped roadmap features.
- Applicable risks include TH-001, TH-008, TH-022, TH-023, TH-024, TH-025, TH-026 and
  TH-027 from the [system threat model](../../docs/security/threat-model.md#threat-register-stride-and-abuse-cases).
  R001 also addresses TH-018 for the active server disk protection boundary. USB backup
  media protection and restore verification remain allocated to R011. Relevant open
  decisions are OQ-02, OQ-03, OQ-05 and TM-D01, TM-D05, TM-D07, TM-D08.
- First-release operational monitoring relies on operator-initiated local health
  checks and log review. Automated failure notifications are outside R001 scope.
- The current stable desktop Firefox release is the required first-release browser
  acceptance target. Record the exact browser version in candidate validation evidence.
- Framework, runtime versions, concrete service contracts, storage/migration layout,
  at-rest protection and key recovery design, network and certificate configuration,
  resource limits, dependency tooling, exact verification commands and remaining
  thresholds are planning decisions for G02 under the approved project constraints.
  Approve the applicable
  engineering standards or establish approved controls in the feature plan before
  affected implementation. No framework/tool choice or coverage threshold is
  approved by this specification alone. The plan must define the home-network test
  environment, fresh navigation measurement procedure, and trial count for the confirmed
  five-second shell latency limit.
- The G02 and integration/release workflows must satisfy the
  [constitution](../../.specify/memory/constitution.md), including the recorded
  post-task G02 decision and required verification. This specification anticipates
  evidence and authorization for those later gates.
- G01 requires explicit maintainer approval of this specification before planning.
  Specification-quality validation measures completeness and testability; all
  implementation, deployment and runtime verification remain pending.
