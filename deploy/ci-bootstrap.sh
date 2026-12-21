#!/bin/bash
# Provision previously approved, digest-pinned tools in the disposable runner.
set -euo pipefail
umask 077
root=${RUNNER_TEMP:?runner temporary directory required}/r001-tools
mkdir -p "$root/bin" "$root/python" "$root/node"
lock=deploy/toolchain.lock.json
fetch() {
    local selector=$1 destination=$2 url checksum
    url=$(jq -er "$selector.url" "$lock")
    checksum=$(jq -er "$selector.sha256" "$lock")
    [[ $url == https://* && $checksum =~ ^[a-f0-9]{64}$ ]]
    curl --fail --location --silent --show-error --proto '=https' --output "$destination" "$url"
    printf '%s  %s\n' "$checksum" "$destination" | sha256sum --check --status
}
fetch '.bootstrap.python' "$root/python.tar.gz"
tar --extract --gzip --file "$root/python.tar.gz" --directory "$root/python" --strip-components=1 --no-same-owner
fetch '.bootstrap.uv' "$root/uv.tar.gz"
tar --extract --gzip --file "$root/uv.tar.gz" --directory "$root/bin" --strip-components=1 --no-same-owner
fetch '.bootstrap.node' "$root/node.tar.xz"
tar --extract --xz --file "$root/node.tar.xz" --directory "$root/node" --strip-components=1 --no-same-owner
if [[ ${1:-} == scanners ]]; then
    fetch '.tools.shellcheck' "$root/shellcheck.tar.xz"
    tar --extract --xz --file "$root/shellcheck.tar.xz" --directory "$root/bin" --strip-components=1 --no-same-owner --wildcards '*/shellcheck'
    fetch '.tools.gitleaks' "$root/gitleaks.tar.gz"
    tar --extract --gzip --file "$root/gitleaks.tar.gz" --directory "$root/bin" --no-same-owner gitleaks
    fetch '.tools.trivy' "$root/trivy.tar.gz"
    tar --extract --gzip --file "$root/trivy.tar.gz" --directory "$root/bin" --no-same-owner trivy
fi
printf '%s\n' "$root/python/bin" "$root/node/bin" "$root/bin" >> "${GITHUB_PATH:?}"
printf 'R001_CI_PYTHON=%s\n' "$root/python/bin/python3.13" >> "${GITHUB_ENV:?}"
