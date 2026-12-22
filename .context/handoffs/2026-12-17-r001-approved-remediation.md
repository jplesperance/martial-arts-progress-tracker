# R001 approved analysis remediation

- Local date: 2026-12-17 (2026-12-18 UTC).
- Branch: `feature/001-secure-application-foundation`.
- Base: `1a0f930f81c61a7cecfc098a2325f0a3f80bcfbc`.
- Authorization: the maintainer approved the ten-finding remediation proposal for application to the R001 planning artifacts. No application implementation, installation, production operation, commit or deployment was authorized or performed.

## Changes

- Added the approved trusted IPv4/IPv6 clarification to the existing specification without changing FR/SC wording. Synchronized plan, research, feature data model, contracts, tasks, quickstart, architecture and proposed ADR-006.
- Recorded tracker.home.arpa local DNS, one-year HSTS including subdomains, private upstream and local probe mTLS, distinct trust/key material, peer restrictions and CSP object-src/base-uri restrictions.
- Documented authenticated-storage feasibility and protected persistent host journald with manual operator review. Two ASVS target items remain open: V11.3.3 and V16.4.3. No gap or risk acceptance inferred.
- Clarified bootstrap verification before dependency setup, source-specific audit freshness and operational remediation deadlines, test-only external marker boundary and coverage configuration versus measurement.
- Preserved all 48 unchecked task IDs and the 40 original reviewer checklist markers. Added four unchecked re-review items CHK041–CHK044. The specification checklist remains unchanged.

## Verification

V014 in the feature validation index records the actual static checks, including 48 tasks, ordered dependencies, 19 requirement mappings, 75 field citations (52 distinct including two marker aliases), all 7 response no-store headers and OpenAPI local references, exact 253-ID ASVS inventory (116 applicable, 135 proposed N/A, 2 open), local links and unchanged approved requirement/criteria text and constitution/profile. No test or gate execution is claimed.

## Remaining before implementation

Obtain separate authorization for disposable-storage feasibility work when required, record supported mechanism evidence or explicit ASVS target-gap disposition, resolve journald retention/separation/detection/escalation, record actual dual-stack host/DNS/TLS/key/CI/bootstrap/advisory profiles and diagnostic attribution, complete the four checklist re-reviews and final ADR/engineering control approval. Run the applicable analysis, validation and IMPLEMENT readiness reviews and record explicit maintainer G02 before any setup or implementation. G01 remains passed and G03–G05 are not run. No risk acceptance inferred.
