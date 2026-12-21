"""Export registered application API operations without starting a listener."""

import argparse
import json
import tempfile
from pathlib import Path

from martial_arts_tracker.app import create_app
from martial_arts_tracker.config import Config


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as name:
        directory = Path(name)
        config = Config(directory, "cdbd829b-2578-4fe4-8d30-1b3d26cb984b", "172.31.80.2", "schema")
        schema = create_app(config, directory).openapi()
        args.output.write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
