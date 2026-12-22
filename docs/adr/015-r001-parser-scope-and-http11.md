# ADR-015 — R001 parser scope and HTTP/1.1 ingress

- Status: Accepted, 2026-12-22 UTC, by the project maintainer.
- Extends [ADR-008](008-r001-caddy-parser-431.md), [ADR-009](009-r001-caddy-parser-400-501.md) and [ADR-012](012-r001-locked-caddy-source-build.md).

## Decision

The independent security review and exact source-built Caddy/Go candidate `2f35830bffbcfa338bf5d3a0d15b2fc4100fe129` reproduced these additional pre-routing outcomes on both trusted address families. The maintainer approved the listed cases and restricting R001 HTTPS to HTTP/1.1.

| Input | Status | Fixed response body |
|---|---:|---|
| Invalid HTTP method token, malformed HTTP version, or malformed request URI | 400 | `400 Bad Request` |
| Malformed Host header value | 400 | `400 Bad Request: malformed Host header` |
| Unsupported Expect value | 417 | Empty |
| Unsupported HTTP protocol version | 505 | `505 HTTP Version Not Supported: unsupported protocol version` |
| Recognized plaintext HTTP sent to the HTTPS port | 400 (HTTP/1.0 transport diagnostic) | `Client sent an HTTP request to an HTTPS server.` followed by a newline |

The existing bounds apply. Each HTTPS parser response is fixed, generic and at most 120 bytes, closes the HTTP/1.1 connection and contains no reflected request, application data or executable markup. The plaintext diagnostic is a fixed pre-TLS error with no HTTP application service. No listed input reaches the upstream or changes storage. Healthy requests recover. Only these specific cases and ADR-008/009 cases may omit security/cache headers. All routed errors retain the required headers and status-specific contract.

HTTP/2 is disabled for R001 because its protocol-specific pre-router stream errors and header behavior differ from the approved response contract. The approved browser service remains HTTPS/TLS 1.2 or 1.3 on both address families. HTTP/2 is not required by R001. Any later HTTP/2 enablement must re-review parser behavior and the trust boundary.

## Verification

T015/T019/T025/T026/T041/T043 exercise each listed input, verified fixed responses, closure, ALPN excluding HTTP/2, independent upstream capture and subsequent ready control with unchanged encrypted store. Confirm expected IPv4/IPv6 Firefox load and offline/restart/recovery behavior; retain all routed authority, Origin, unsupported-method and framing checks. The prior candidate revealed nonconforming alternate-port authority and nominated headers; the same-change route fixes must pass exact-candidate regression. Any unapproved parser behavior blocks acceptance.
