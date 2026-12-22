#!/bin/sh
# Install only the reviewed and signed amd64 APK archives.
set -eu
lock=$1
repository=$2
test "$(apk --print-arch)" = x86_64
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
set --
while read -r hash filename; do
    printf '%s  %s\n' "$hash" "$filename" | grep -Eq '^[a-f0-9]{64}  [A-Za-z0-9_]+[A-Za-z0-9_.+-]*\.apk$'
    wget -q -O "$filename" "$repository/x86_64/$filename"
    set -- "$@" "./$filename"
done < "$lock"
test "$#" -gt 0
sha256sum -c "$lock"
apk verify "$@"
apk add --no-network --no-cache "$@"
# Verify the installed versions as well as the downloaded artifacts.
installed=$(apk info --no-network -v)
for file do
    package=${file#./}
    printf '%s\n' "$installed" | grep -Fx "${package%.apk}"
done
