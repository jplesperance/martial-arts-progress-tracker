#!/bin/bash
# Use maintained Docker publisher packages on the disposable Ubuntu CI runner.
set -euo pipefail
umask 077
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]]
grep -qx 'ID=ubuntu' /etc/os-release
grep -qx 'VERSION_CODENAME=noble' /etc/os-release
[[ $(dpkg --print-architecture) == amd64 ]]
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
lock="$repo/deploy/ci-docker.sha256"
work=$(mktemp -d "${RUNNER_TEMP:?runner temporary directory required}/r001-docker.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
pool=https://download.docker.com/linux/ubuntu/dists/noble/pool/stable/amd64
packages=()
while read -r checksum name; do
    [[ $checksum =~ ^[a-f0-9]{64}$ && $name =~ ^[a-zA-Z0-9.+~_-]+[.]deb$ ]]
    curl --fail --location --silent --show-error --proto '=https' --output "$work/$name" "$pool/$name"
    printf '%s  %s\n' "$checksum" "$work/$name" | sha256sum --check --status
    packages+=("$work/$name")
done < "$lock"
[[ ${#packages[@]} == 6 ]]
chmod 755 "$work"
chmod 644 "${packages[@]}"
# Quiesce the disposable runner's old daemon and socket before upgrading its
# container runtime. Restart containerd before starting the pinned Docker daemon.
sudo -n systemctl stop docker.service docker.socket
sudo -n apt-get install --yes --no-install-recommends --no-remove "${packages[@]}"
for package in "${packages[@]}"; do
    name=$(dpkg-deb --field "$package" Package)
    expected=$(dpkg-deb --field "$package" Version)
    test "$(dpkg-query -W -f '${Version}' "$name")" = "$expected"
done
sudo -n systemctl restart containerd.service
if ! sudo -n systemctl restart docker.service; then
    sudo -n systemctl status docker.service --no-pager --lines=10 || true
    sudo -n systemctl reset-failed docker.service
    sudo -n systemctl restart containerd.service
    sudo -n systemctl start docker.service
fi
test "$(docker version --format '{{.Server.Version}}')" = 29.10.2
compose_version=$(docker compose version --short)
test "${compose_version#v}" = 5.8.1
dpkg-query -W docker-ce docker-ce-cli docker-ce-rootless-extras containerd.io docker-buildx-plugin docker-compose-plugin
