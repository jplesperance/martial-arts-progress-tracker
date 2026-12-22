# Security

R001 provides a read-only local foundation for the martial arts progress tracker. The approved operating profile requires trusted LAN HTTPS with HTTP/1.1, trusted local certificates and mutual TLS for the private proxy and readiness probe connections.

Follow the [guarded host setup](deploy/host-setup.md) for network restrictions, protected local storage, certificate handling and recovery. Never expose the private application listener, operator commands, certificate private keys or persistent data to untrusted clients. Keep credentials and sensitive diagnostic material out of source and validation records.

Report suspected vulnerabilities privately to the project maintainer with reproduction steps, affected revision and security impact. Avoid including secrets or personal data in a public issue.

The [threat model](docs/security/threat-model.md), [security verification matrix](specs/001-secure-application-foundation/security-verification.md) and [validation record](specs/001-secure-application-foundation/validation.md) document the approved scope, candidate-specific test results, advisory dispositions and remaining verification. Production deployment requires the separate approved integration and release gates.
