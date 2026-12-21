import json
from pathlib import Path

from scripts.build_candidate import image_references


def test_pinned_image_references_cover_dockerfile_and_proxy() -> None:
    manifest = json.loads(Path("deploy/toolchain.lock.json").read_text())
    images = image_references(manifest, Path("Dockerfile").read_text())
    assert set(images) == {"python", "node", "uv", "caddy"}
    assert all("@sha256:" in image for image in images.values())
