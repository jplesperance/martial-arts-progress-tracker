#!/bin/sh
# Install the exact publisher musl toolchain components into one prefix.
set -eu
lock=$1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
while read -r hash filename; do
    printf '%s  %s\n' "$hash" "$filename" | grep -Eq '^[a-f0-9]{64}  [a-z0-9_.-]+\.tar\.xz$'
    wget -q -O "$filename" "https://static.rust-lang.org/dist/$filename"
done < "$lock"
sha256sum -c "$lock"
mkdir -p /opt/rust
for component in rustc cargo rust-std; do
    archive="$component-1.100.1-x86_64-unknown-linux-musl"
    tar -xJf "$archive.tar.xz"
    case "$component" in
        rust-std) directory=rust-std-x86_64-unknown-linux-musl ;;
        *) directory=$component ;;
    esac
    cp -a "$archive/$directory/." /opt/rust/
done
/opt/rust/bin/rustc --version
/opt/rust/bin/cargo --version
