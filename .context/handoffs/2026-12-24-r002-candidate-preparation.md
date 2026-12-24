# R002 candidate preparation

Branch `feature/002-local-accounts-authorization`, based on integrated R001 revision `5c17fcbb753c435015ae419074b9fe6d193bbfc6`. The maintainer authorized expanding the dedicated guest from 80 GiB to 120 GiB, a local candidate commit and independent reviewer agents. See R002 validation V018–V019 for actual results and report identities.

The guest root filesystem has 41 GiB available. The separate LUKS disk stayed locked. No ordinary workload or store was used. Independent reviewers identified interrupted file publication, early SQLite sidecar handling, the missing guarded key restore command, and journal attribution and continuity. Implemented and retested the fixes before source freeze. Tested the real SQLite verifier with synthetic same-key and wrong-key copies and ran bounded guest probes against cached Alpine Python and the Docker journal.

T042 requires the exact Bandit disposition and comparator. Raw report SHA-256 `f69deb3fb7dd3268903e534d974c02ee5f1aa4aee8d70118ad3d0f33e4d205a9` is retained at `/tmp/r002-bandit-revised-final.json`. After T042, verify the exact clean local commit in the dedicated guest under T043 and continue T044–T047. Actual image and graph audit, guarded packaged tests, host recovery and aggregate G03 remain pending. No push, integration or release authorized.
