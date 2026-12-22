#!/bin/bash
# Build the two reviewed Go command-line scanners from pinned release source.
set -euo pipefail
umask 077
root=$(realpath "${1:?protected standalone tool directory required}")
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
lock="$repo/deploy/toolchain.lock.json"
mkdir -p "$root/bin" "$root/scanner-evidence"
work=$(mktemp -d "$root/scanner-build.XXXXXXXX")
trap 'chmod -R u+rwX "$work"; rm -rf -- "$work"' EXIT

fetch() {
    local selector=$1 url_field=$2 hash_field=$3 destination=$4 url checksum
    url=$(jq -er "$selector.$url_field" "$lock")
    checksum=$(jq -er "$selector.$hash_field" "$lock")
    [[ $url == https://* && $checksum =~ ^[a-f0-9]{64}$ ]]
    curl --fail --location --silent --show-error --proto '=https' --output "$destination" "$url"
    printf '%s  %s\n' "$checksum" "$destination" | sha256sum --check --status
}

fetch '.tools.go' url sha256 "$work/go.tar.gz"
tar -xzf "$work/go.tar.gz" -C "$work" --no-same-owner
export PATH="$work/go/bin:$PATH"
export GOTOOLCHAIN=local GOOS=linux GOARCH=amd64 CGO_ENABLED=0
export GOPROXY=https://proxy.golang.org GOSUMDB=sum.golang.org GOENV=off
export GOWORK=off GOFLAGS='' GOPRIVATE='' GONOSUMDB=none GONOPROXY=none GOINSECURE=''
export GO111MODULE=on GOEXPERIMENT='' GOAMD64=v1 GOPATH="$work/go-path"
export GOMODCACHE="$work/go-mod" GOCACHE="$work/go-cache"
export GOTMPDIR="$work/go-tmp"
mkdir "$GOTMPDIR"
test "$(go version)" = "go version go$(jq -er '.tools.go.version' "$lock") linux/amd64"

for tool in gitleaks trivy; do
    fetch ".tools.$tool" source_url source_sha256 "$work/$tool.tar.gz"
    source_dir="$work/$tool"
    mkdir "$source_dir"
    tar -xzf "$work/$tool.tar.gz" -C "$source_dir" --strip-components=1 --no-same-owner
    cp "$repo/deploy/scanners/$tool/go.mod" "$repo/deploy/scanners/$tool/go.sum" "$source_dir/"
    (
        cd "$source_dir"
        sha256sum go.mod go.sum > "$root/scanner-evidence/$tool-lock.sha256"
        go mod download
        go mod verify
        go list -mod=readonly -m all > "$root/scanner-evidence/$tool-modules.txt"
        version=$(jq -er ".tools.$tool.version" "$lock")
        if [[ $tool == gitleaks ]]; then
            GOPROXY=off go build -p=2 -mod=readonly -trimpath -buildvcs=false -tags=gore2regex \
                -ldflags="-s -w -X=github.com/zricethezav/gitleaks/v8/version.Version=$version" -o "$work/$tool.bin" .
            test "$("$work/$tool.bin" version)" = "$version"
        else
            GOGC=50 GOPROXY=off go build -p=1 -mod=readonly -trimpath -buildvcs=false \
                -ldflags="-s -w -extldflags -static -X github.com/aquasecurity/trivy/pkg/version/app.ver=$version" \
                -o "$work/$tool.bin" ./cmd/trivy/
            "$work/$tool.bin" --version | grep -Fx "Version: $version"
        fi
        sha256sum -c "$root/scanner-evidence/$tool-lock.sha256"
        go version -m "$work/$tool.bin" > "$root/scanner-evidence/$tool-binary-modules.txt"
        expected=$(jq -er ".tools.$tool.executable_sha256" "$lock")
        [[ $expected =~ ^[a-f0-9]{64}$ ]]
        printf '%s  %s\n' "$expected" "$work/$tool.bin" | sha256sum --check --status
        install -m 700 "$work/$tool.bin" "$root/bin/$tool"
        (cd "$root/bin" && sha256sum "$tool") > "$root/scanner-evidence/$tool-binary.sha256"
    )
    rm -rf -- "$source_dir" "$work/$tool.tar.gz"
done
