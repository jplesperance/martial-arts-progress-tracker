# ADR-014 — R001 pnpm and Node 26 LTS

- Status: Accepted, 2026-12-22 UTC, by the project maintainer after evaluation of an npm-free build and the unchanged frontend graph.
- Scope: frontend build, authoring, CI and dependency verification. Supersedes the Node and npm portions of ADR-010.

## Decision

Use the publisher's verified native pnpm 12.30.1 release artifacts for Linux amd64 glibc and musl. Import the existing npm lock to `frontend/pnpm-lock.yaml` and verify the same 225 package/version identities and registry integrities. Keep the actual frontend application package versions, disabled lifecycle scripts and frozen installs. Pin the tool through the bootstrap manifest and package engine fields to prevent package-manager self-installation from silently expanding the graph.

Use Node 26.15.1 LTS from the verified official signed Node release for the Ubuntu authoring/CI profile and the exact signed Alpine Node APK with its separately hash-locked dependencies for the musl frontend stage. Extract only the Node executable and license from the verified glibc archive. Capture actual installed native package identities from the physical pnpm virtual store in both contexts. Reconcile each to the compatible lock resolutions, independently verify the full advisory graph and registry signatures in both contexts and retain distinct platform evidence.

## Alternatives and consequences

npm's current vendor releases depend on the vulnerable tar 7 API; directly installing tar 8 failed the exact locked frontend installation while unmodified npm passed. The coordinated upstream migration was still under review. The evaluated pnpm release uses a fixed tar 8 line, supports frozen lockfile imports and verifies npm registry signatures. Actual imported lock retained all 225 identities, host graph audit and registry signatures passed, and the frontend lint, types, four tests and coverage passed on Node 26.15.1 with byte-identical frontend assets. The exploratory musl image with signed Node 26.15.1 APKs also scanned with zero vulnerability/secret findings. Pinning pnpm through packageManager metadata in the experiment expanded the tool dependency graph; the finalized setup pins the executable and engines and retains the original 225-package lock. Verify the fresh actual package-manager distribution graph and builder scan on the committed candidate.

## Verification

T003/T004/T016/T023/T036/T038/T040/T043 verify signed Node release and APK provenance, verified pnpm artifacts and exact lock, actual frozen and script-disabled install in both native platforms, full graph and signature reconciliation, identical application artifacts, all frontend lint/types/tests/coverage, package/tool provenance, image SBOM and fresh audits. Preserve the checked-in source and the prior candidate evidence for rollback.
