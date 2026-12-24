# R001 guarded isolated deployment

The approved reference is an isolated Ubuntu 26.04.1 LTS amd64 host with maintained Docker
Engine (28 or later), compatible Compose, IPv4 and IPv6 guest/trusted test paths,
local DNS and disposable encrypted storage. The authoring workstation is not this
host. No command here authorizes a change to the real server. Use the actual
pinned toolchain and image identities in [toolchain.lock.json](toolchain.lock.json).

## Protected storage and profile

On the authorized disposable host, use a conventional LUKS2 encrypted device
with a separately held passphrase/recovery material. Mount a local filesystem and
record its filesystem UUID and actual dm-crypt mapping. Create distinct app data
and app TLS directories owned by UID/GID 10001, and proxy data and proxy TLS
directories owned by UID/GID 10002; set directory modes to 0700. Keep SQLite files,
sidecars, staging, proxy CA, service credentials and relevant temporary/swap
contents under the approved protection. Service roots are read-only; no Docker
socket, privileged containers or host devices are mounted. The guard refuses
unmounted, wrong, overlapping or incorrectly owned directories.

The tracked public `deploy/Caddyfile` is mounted read-only and must be readable
by the proxy's UID/GID 10002. A normal 0644 checkout satisfies this requirement.
The synthetic acceptance fixture `tests/integration/persistence_fixture.py`
likewise needs read access for UID/GID 10001 when running the isolated tests.
Use the exact tracked file contents. Keep service credentials and protected
storage at their documented restricted permissions.

Copy [profile.env.example](profile.env.example) to an absolute operator-owned
directory mode 0700, file mode 0600. Replace all illustrative values with the
approved isolated profile. Generate a fresh canonical installation UUID.
Set the locally installed exact app/proxy image IDs (`sha256:` plus 64 hex digits).
Use the candidate manifest's runtime and proxy stage IDs after loading the verified
archives. The proxy stage uses the verified Caddy v2.11.9 module build on the
pinned, signed-package-patched Alpine base (ADR-012). Select distinct,
non-overlapping ingress/backend subnets, trusted IPv4/IPv6 prefixes, host interface
and approved proxy/app addresses; ensure no collisions with existing networks.
The guard parses the profile as data, rejecting shell expansions, unknown fields
and duplicates. Do not pass credentials through environment variables.

## Local TLS

Configure a stable local A and AAAA record for `tracker.home.arpa` pointing to the
approved LAN addresses. Caddy uses its own protected local browser CA in the
proxy-only volume, offline. Verify its root fingerprint out of band and install
only the public root in an approved Firefox test profile. Caddy's automatic
trust-store installation is disabled. Never bypass trust
warnings. The approved R001 parser behavior in ADR-008/009/015 permits security/cache header omission only for the enumerated pre-routing 400, 417, 431, 501, 505 and fixed plaintext HTTPS-port diagnostic. HTTPS ingress supports HTTP/1.1. Verify the exact fixed bounded plaintext or empty 417, closure, no upstream forwarding or state change, ALPN and healthy subsequent requests. Routed failures retain their required headers.

For internal service mTLS, provision separate dedicated internal server and
client issuers offline, retaining both issuer keys in operator-controlled protected
storage. Issue a server certificate with DNS SAN `app` and IP SAN `127.0.0.1`,
server authentication extended usage, and distinct client-authentication
certificates for the Caddy proxy and local probe. Only these two service client
identities may be issued under the dedicated client issuer. Use maintained crypto
tools, verify validity, SANs, trust anchors and intended key usage before transfer.

| Directory | Files |
|---|---|
| App TLS | server.crt, server.key, client-ca.crt, server-ca.crt, probe.crt, probe.key |
| Proxy TLS | proxy.crt, proxy.key, server-ca.crt |

All service TLS files must be mode 0600 and owned by the relevant service. Browser CA private keys remain
separate. Never copy issuer private keys into containers. Rotate before expiry
through guarded stop, protected credential replacement and verified restart;
replace compromised leaf credentials and affected trust roots and retest denials.
Uvicorn requires trusted client certificates and uses the actual peer address
rather than forwarded identity. Probe requests verify the loopback SAN. Caddy
verifies the upstream SAN and explicit internal trust anchor and rejects inbound
forwarded identity headers. Neither path falls back to plaintext.

## Firewall prerequisite

An authorized operator must establish and review dedicated rules in the isolated
test namespace before guarded start. Use Docker's iptables backend with IPv6
enabled for the ingress network. Do not replace unrelated host firewall policy.
`verify-firewall` checks the dedicated chains exist, are first in the relevant
parent chains, contain the expected ordered rule actions with terminal RETURN,
and contain every expected rule. Actual packet-path testing remains mandatory;
the checks alone do not establish that the host is isolated.

Use the approved profile values in the following **ordered** rule inventory.
For IPv4 the first DOCKER-USER rule jumps to R001_V4; for IPv6 it jumps to
R001_V6. Each jump is unconditional. Preserve existing rules following the jump.

| Chain | Ordered rules |
|---|---|
| R001_V4 | RETURN established/related; RETURN approved interface+trusted IPv4 source+TCP original destination host IPv4:443; DROP other TCP original destination host IPv4:443; RETURN exact proxy backend IPv4 → app backend IPv4 TCP 8000; DROP destination backend subnet; DROP source backend subnet; DROP destination ingress IPv4 subnet; DROP source ingress IPv4 subnet; RETURN |
| R001_V6 | RETURN established/related; RETURN approved interface+trusted IPv6 source+TCP original destination host IPv6:443; DROP other TCP original destination host IPv6:443; DROP destination ingress IPv6 subnet; DROP source ingress IPv6 subnet; RETURN |
| R001_OUT4 (first OUTPUT jump) | REJECT destination backend IPv4 subnet; REJECT destination ingress IPv4 subnet; RETURN |
| R001_OUT6 (first OUTPUT jump) | RETURN ICMPv6 neighbor solicitation (type 135), hop limit 255, destination exact proxy ingress IPv6; RETURN ICMPv6 neighbor advertisement (type 136), hop limit 255, destination exact proxy ingress IPv6; REJECT destination ingress IPv6 subnet; RETURN |
| R001_IN4 (first INPUT jump) | RETURN approved interface+trusted IPv4 source to host IPv4 TCP 443; DROP remaining host IPv4 TCP 443; RETURN |
| R001_IN6 (first INPUT jump) | RETURN approved interface+trusted IPv6 source to host IPv6 TCP 443; DROP remaining host IPv6 TCP 443; RETURN |

The read-only verifier uses exact `iptables -C` and `ip6tables -C` arguments
for each rule; use these as reference when provisioning. The host's baseline
policy, router (no port forwarding or UPnP), actual Docker routes and egress
must be reviewed and tested for both address families. No direct app port is
published and the backend bridge is internal. Caddy independently restricts
the original remote address to approved prefixes and serves only the approved
authority. The service listener is authenticated mTLS with peer restrictions.
Test permitted same-LAN access, guest/internet/direct ingress and blocked
unnecessary egress, including attempted access to backend and proxy bridge
addresses. If Docker rule ordering or address translation breaks this design,
stop and resolve the profile before using it.

IPv6 neighbor discovery between the host bridge gateway and the exact proxy is
required for the proxy to return traffic to the trusted LAN. The two narrow
host-output ICMPv6 rules allow this link-level control traffic with hop limit
255. The subsequent ingress-subnet rejection continues to deny direct host
TCP access. Verify actual IPv4 and IPv6 HTTPS paths after setting these rules.

## Diagnostics

Use the dedicated isolated reference host's persistent protected journald
profile (30 MiB aggregate target, 10 MiB file target, three-file retention
target, configured 600 messages per 30-second burst). Establish actual
effective rate limiting, active-file overhead, loss counters and retention
through isolated tests. Verify access to journal history is restricted and
containers cannot modify it. Actual home-server configuration requires
reviewed equivalent bounds without modifying unrelated logging. Do not store
credentials or raw requests. Operator manual review: retrieve service/guard
events when needed, assess the event and affected installation, preserve
restricted evidence, stop unsafe service, investigate/remediate and revalidate
before restart. The two approved R001 ASVS gaps remain subject to R002 review.

## Commands

Use the verified candidate artifacts and approved isolated profile only. The
wrapper validates profile, mount and local image identity before initialization
or start; start additionally verifies the approved firewall rules. Stop/status
work when the protected volume is unavailable.

```sh
deploy/guarded-compose --env-file /absolute/protected/test-profile.env --project-name r001-verify init
deploy/guarded-compose --env-file /absolute/protected/test-profile.env --project-name r001-verify start
deploy/guarded-compose --env-file /absolute/protected/test-profile.env --project-name r001-verify status
deploy/guarded-compose --env-file /absolute/protected/test-profile.env --project-name r001-verify stop
```

For authorized isolated maintenance, use the same profile and project. `migrate`
stops both services, verifies the existing R001 head and creates a protected
`.pre-migrate-*` recovery copy. It exercises Alembic on a separate stage and
leaves the services stopped. R001 has one approved head (`0001_foundation`),
so this operation does not create a predecessor or change the active schema.
Select the exact verified recovery filename only after reviewing the installation,
copy and expected revision. Recovery stages and validates the copy, retains any
damaged active store in the protected directory and atomically restores the
compatible database. Pending SQLite sidecars require operator review. Review
available space and the retained copies before maintenance.

```sh
deploy/guarded-compose --env-file /absolute/protected/test-profile.env --project-name r001-verify migrate
deploy/guarded-compose --env-file /absolute/protected/test-profile.env --project-name r001-verify migrate --recover '.pre-migrate-REPLACE_WITH_VERIFIED_BASENAME'
deploy/guarded-compose --env-file /absolute/protected/test-profile.env --project-name r001-verify replace
```

Substitute the verified copy basename for the placeholder in the recovery command.
Use `replace` with the exact approved local compatible image ID in the original
profile. The guard stops the original services and recreates them without image
pulls or volume removal. Readiness must succeed within the bounded startup
interval. On failure the guard stops the services for operator investigation.
Recheck the stored installation identity and synthetic marker in the isolated
acceptance environment before recording replacement success.

Do not run bare Compose start or bypass the guard. After reboot the operator
must locally unlock and mount the expected volume before guarded start. Local maintenance, replacement and protected recovery behavior passed exact final isolated G03 packaged checks. Rerun required acceptance against each affected integration or release candidate.
All actual packaged ingress, mTLS, protected storage, reboot and Firefox tests
remain required by the [validation guide](../specs/001-secure-application-foundation/quickstart.md).

## R002 account key and host security review

Add `R002_ACCOUNT_KEY_FILE` to the protected operator profile. Its absolute
path must be under an operator-owned mode-0700 parent outside the encrypted
application volume. Stop the application before running the guarded
`account-key-init` operation on a fresh installation or validated R001 source.
The guard creates one mode-0400 file owned by service UID 10001 and refuses to
replace an existing key. Take a separately protected copy through the authorized
operator procedure. The application receives the key in a read-only file mount
under `/run`. Keep key bytes out of profiles, command arguments, logs and support
records.

For a missing or damaged key, keep the service stopped. Use the privileged
operator context with a root-owned profile, key parent and recovery copy. Run
`deploy/guarded-compose --env-file /absolute/protected/test-profile.env --project-name r001-verify account-key-restore /absolute/trusted/key-copy`.
The guard verifies the trusted copy against the current installation and manifest
before and after atomic publication.
The [key recovery contract](../specs/002-local-accounts-authorization/contracts/operations.md#account-integrity-key-recovery)
defines the validation and failure conditions. Use the guard's exclusive
maintenance boundary for verification and publication. If provenance or state
cannot be verified, leave the service stopped and preserve the protected store.

On the authorized guest, the operator may install the repository's
`scripts/review_security_events.py` as root-owned
`/usr/local/libexec/r002/review_security_events.py`, and install the two
`deploy/r002-security-review.*` units under `/etc/systemd/system`. After
validating the units, use `systemctl daemon-reload` and
`systemctl enable --now r002-security-review.timer`. Run account administration
through the privileged operator guard so its result events have verified host
journal attribution. View bounded alert state with
`sudo /usr/bin/python3 -I /usr/local/libexec/r002/review_security_events.py status`.
A stale status requires checking the timer and protected journal before
relying on recent detection. Keep an affected service stopped during an
integrity incident and review the restricted evidence before recovery.
Application records must come from the root Docker service with the expected
container tag. The monitor verifies its exact journal checkpoint and alerts
when the saved record is no longer available.
A rejected account manifest or failed key check produces an integrity alert even
when startup fails. The guard also records an integrity failure from a live
account command in the host journal before returning the public failure code.
