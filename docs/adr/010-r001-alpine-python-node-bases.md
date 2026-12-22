# ADR-010 — R001 Alpine Python and Node container bases

- Status: Accepted, 2026-12-22 UTC, by project maintainer.
- Scope: Python build/runtime and Node frontend build container bases for R001; amends [ADR-006](006-r001-foundation-design.md) and the Trixie/Bookworm remediation selection in V050.
- Baseline: `d3ab85ed80ef6245a9eb76ad7cfe2759b68ed73d`; isolated exploratory comparison performed using the previous committed application source.

## Decision

The maintainer explicitly approved switching Python and Node to Alpine after the comparative scans. Adopt the publisher's official Linux amd64 Alpine 3.25 images, CPython 3.13.18 and Node 24.24.0 (bundled npm 11.21.3), pinned to the tested OCI child manifests and recorded index digests in `deploy/toolchain.lock.json`. The reference operating system in ADR-007 remains Ubuntu 26.04.1. The already-Alpine Caddy and uv pins remain independently reviewed inputs. Keep existing Python and npm application locks, wheel-only Python installation, no lifecycle install scripts, existing resource/trust/storage limits and least-privilege runtime.

| Same-source comparative scope | Debian | Alpine |
|---|---:|---:|
| Python publisher base | 219 | 21 |
| Python derived runtime | 211 | 13 |
| Node publisher base | 293 | 39 |
| Frontend build stage | 293 | 39 |

Actual fresh comparative Trivy scan on the dedicated guest used the same database for each scope. The experimental Alpine build with existing locks and wheel-only resolution succeeded. After correcting temporary archive permissions to match normal Git files, the app imported as its non-root runtime user and assets were present. The 19 runtime distributions exactly matched the Debian artifact; Python was 3.13.18 and SQLite 3.54.1; frontend Node/npm versions and bundled tar 7.5.22 matched. Four high runtime Alpine findings had listed package fixes; Node's 22 high bundled tar findings persisted. These remain actual review work. There is no blanket risk disposition.

## Alternatives and consequences

Retaining Debian glibc would preserve the prior package platform but retain much larger OS-package finding scope. Alpine's musl libc reduces measured OS/package findings and changes native wheel and npm binding selection. Official Python and Node maintain Alpine variants ([Python image guidance](https://github.com/docker-library/docs/blob/master/python/README.md), [Node image guidance](https://github.com/nodejs/docker-node)); the [Alpine 3.25 release branch](https://www.alpinelinux.org/releases/) remains supported. The locked Python distributions remain unchanged; the frontend uses the appropriate locked Linux amd64 musl native bindings. The Ubuntu authoring/CI npm install uses glibc native bindings from the same full lock. Verify each installed platform graph independently and verify registry signatures for both actual contexts. Changes to the C library and SQLite require actual packaged, storage, privilege, TLS, recovery and offline acceptance against the new exact candidate. Retain prior image artifacts for controlled rollback and preserve existing ordinary/disposable database semantics.

## Verification

T004/T025/T026/T032/T036/T038/T040/T043 verify exact publisher manifest identity, platform-specific package selection and signature scope, two retained clean builds, actual packaged and recovery behavior and fresh advisory/SBOM review. No prior scanner dispositions transfer to changed images without exact applicability and approval evidence. Record any new required package patch or unresolved vulnerability. A failure of package parity, target-specific native binding, runtime behavior or security control blocks acceptance.
