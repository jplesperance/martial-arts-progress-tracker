#!/bin/sh
# Reproducibly build the released uv source with the reviewed RSA dependency fix.
set -eu
inputs=/build/inputs
work=/build/uv-source
mkdir "$work"
trap 'rm -rf "$work"' EXIT
cd "$work"
wget -q -O uv-source.tar.gz https://codeload.github.com/astral-sh/uv/tar.gz/5fa93ac02c84eea0a6dd6eb672562b94d79a75a6
sha256sum -c "$inputs/source.sha256"
tar -xzf uv-source.tar.gz --strip-components=1
rm uv-source.tar.gz
patch --batch --fuzz=0 -p1 < "$inputs/reqsign.patch"
cp "$inputs/Cargo.lock" Cargo.lock
cargo fetch --locked --target x86_64-unknown-linux-musl
cargo build --locked --offline --target x86_64-unknown-linux-musl --bin uv -p uv -j 2
cargo tree --locked --offline --target x86_64-unknown-linux-musl -p uv --edges normal,build --prefix none > /build/uv-modules.txt
cmp Cargo.lock "$inputs/Cargo.lock"
cp target/x86_64-unknown-linux-musl/debug/uv /usr/local/bin/uv
strip --strip-all /usr/local/bin/uv
# The same static executable serves Ubuntu CI and Alpine Python builds.
if readelf -l /usr/local/bin/uv | grep -q INTERP || readelf -d /usr/local/bin/uv | grep -q NEEDED; then
    echo "uv executable is dynamically linked" >&2
    exit 1
fi
/usr/local/bin/uv --version
