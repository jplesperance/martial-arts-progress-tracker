# R002 offline password policy data

The lookup derives from Mark Burnett's public-domain password research, as ranked and distributed by [SecLists 2026.2](https://github.com/danielmiessler/SecLists/releases/tag/2026.2). Retain the adjacent SecLists MIT notice when packaging the lookup. The exact publisher commit, source and output identities, and filtering rules are recorded in [R002 research D01](../../specs/002-local-accounts-authorization/research.md#d01--local-authentication-and-credential-policy).

Regenerate with approved Python 3.13 and Unicode 15.1.0. Keep the initial publisher file outside the checkout and build context. The generator reads a local file and validates both the source and output before replacing the destination.

```sh
PYTHONPATH=src python -m scripts.build_password_policy --source "$R002_PASSWORD_SOURCE" --output deploy/password-policy/lookup.sha256
```

The deployed input is the 3,000-line digest lookup plus this attribution and the adjacent license. Runtime lookup is offline.
