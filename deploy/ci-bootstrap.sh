#!/bin/bash
# Provision previously approved, digest-pinned tools in the disposable runner.
set -euo pipefail
umask 077
root=${RUNNER_TEMP:?runner temporary directory required}/r001-tools
mkdir -p "$root/bin" "$root/python" "$root/node" "$root/pnpm"
lock=deploy/toolchain.lock.json
if [[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]]; then
    deploy/ci-docker.sh
fi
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
# The same verified static source build serves CI and the Alpine Python stage.
docker version --format '{{.Server.Version}}'
docker buildx version
df -h "$root"
uv_tag="r001-ci-uv:$(git rev-parse HEAD)"
docker buildx build --platform linux/amd64 --target uv-build --load --tag "$uv_tag" .
uv_image=$(docker image inspect --format '{{.Id}}' "$uv_tag")
docker run --rm --network none --read-only --cap-drop ALL --entrypoint cat "$uv_image" /usr/local/bin/uv > "$root/bin/uv"
chmod 700 "$root/bin/uv"
if [[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]]; then
    # The verified static uv is retained; this job's disposable bootstrap cache is not needed.
    docker image rm "$uv_tag"
    docker buildx prune --all --force
fi
docker version --format '{{.Server.Version}}'
docker buildx version
df -h "$root"
fetch '.bootstrap.node' "$root/node.tar.xz"
node_version=$(jq -er '.bootstrap.node.version' "$lock")
tar --extract --xz --file "$root/node.tar.xz" --directory "$root/node" --strip-components=1 --no-same-owner "node-v$node_version-linux-x64/bin/node" "node-v$node_version-linux-x64/LICENSE"
fetch '.bootstrap.pnpm' "$root/pnpm.tar.gz"
tar --extract --gzip --file "$root/pnpm.tar.gz" --directory "$root/pnpm" --no-same-owner
if [[ ${1:-} == scanners ]]; then
    fetch '.tools.shellcheck' "$root/shellcheck.tar.xz"
    tar --extract --xz --file "$root/shellcheck.tar.xz" --directory "$root/bin" --strip-components=1 --no-same-owner --wildcards '*/shellcheck'
    deploy/scanners/build.sh "$root"
fi
df -h "$root"
printf '%s\n' "$root/python/bin" "$root/node/bin" "$root/pnpm" "$root/bin" >> "${GITHUB_PATH:?}"
printf 'R001_CI_PYTHON=%s\n' "$root/python/bin/python3.13" >> "${GITHUB_ENV:?}"
