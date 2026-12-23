#!/bin/bash
# Encrypt candidate/review evidence before it leaves the approved evidence boundary.
set -euo pipefail
umask 077
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
recipient=B0B61EE5EEDE44513E89A8BA9A1AD589E672E515
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

mode=${1:?seal or unseal required}
source=${2:?source required}
destination=${3:?destination required}
case "$mode" in
    seal)
        [[ -d "$source" && ! -e "$destination" ]]
        keyring="$work/keys"
        mkdir -m 700 "$keyring"
        gpg --homedir "$keyring" --batch --quiet --import "$repo/deploy/evidence/recipient.asc"
        actual=$(gpg --homedir "$keyring" --batch --with-colons --list-keys | awk -F: '$1=="fpr" {print $10; exit}')
        test "$actual" = "$recipient"
        tar -C "$source" -cf - . | gpg --homedir "$keyring" --batch --quiet --trust-model always \
            --recipient "$recipient" --cipher-algo AES256 --compress-algo none \
            --output "$destination" --encrypt
        test -s "$destination"
        ;;
    unseal)
        [[ -f "$source" && ! -e "$destination" ]]
        if [[ -n ${R001_EVIDENCE_KEY_DIR:-} ]]; then
            keyring=$R001_EVIDENCE_KEY_DIR
        else
            : "${R001_EVIDENCE_PRIVATE_KEY:?protected review key required}"
            keyring="$work/keys"
            mkdir -m 700 "$keyring"
            printf '%s\n' "$R001_EVIDENCE_PRIVATE_KEY" | \
                gpg --homedir "$keyring" --batch --quiet --import
        fi
        actual=$(gpg --homedir "$keyring" --batch --with-colons --list-secret-keys | awk -F: '$1=="fpr" {print $10; exit}')
        test "$actual" = "$recipient"
        gpg --homedir "$keyring" --batch --quiet --output "$work/payload.tar" --decrypt "$source"
        mkdir -m 700 "$destination"
        python3 - "$work/payload.tar" "$destination" <<'PY'
import sys
import tarfile
from pathlib import Path, PurePosixPath

destination = Path(sys.argv[2])
with tarfile.open(sys.argv[1]) as archive:
    members = archive.getmembers()
    seen = set()
    for member in members:
        path = PurePosixPath(member.name)
        if (
            not (member.isfile() or member.isdir())
            or path.is_absolute()
            or ".." in path.parts
            or path in seen
        ):
            raise ValueError("evidence archive contains an unsafe or duplicate member")
        seen.add(path)
    archive.extractall(destination, members=members, filter="data")
PY
        ;;
    *) echo "Unknown evidence transport operation" >&2; exit 1 ;;
esac
