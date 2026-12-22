import json
from pathlib import Path

from scripts.build_candidate import image_references


def test_pinned_image_references_cover_dockerfile_and_proxy() -> None:
    manifest = json.loads(Path("deploy/toolchain.lock.json").read_text())
    images = image_references(manifest, Path("Dockerfile").read_text())
    assert set(images) == {"python", "node", "uv", "alpine"}
    assert all("@sha256:" in image for image in images.values())


def test_go_archive_pin_matches_toolchain_lock() -> None:
    manifest = json.loads(Path("deploy/toolchain.lock.json").read_text())
    go = manifest["tools"]["go"]
    digest, filename = Path("deploy/caddy/go-toolchain.sha256").read_text().split()
    assert digest == go["sha256"]
    assert filename == f"go{go['version']}.linux-amd64.tar.gz"
    assert go["url"] == f"https://go.dev/dl/{filename}"
    assert go["url"] in Path("Dockerfile").read_text()
