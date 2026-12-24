"""External fixture for an explicitly authorized disposable R001 database only."""

import argparse
import hashlib
from contextlib import closing

from martial_arts_tracker.config import Config
from martial_arts_tracker.db import maintenance_lock, open_existing, validate_store

ORDINARY = {("table", "account_state"), ("table", "installation"), ("table", "alembic_version")}


def inventory(connection):
    return set(
        connection.execute("SELECT type, name FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'")
    )


def _marker(marker_id: str, marker_value: str) -> int:
    return (
        int.from_bytes(
            hashlib.sha256((marker_id + "\0" + marker_value).encode()).digest()[:4], "big"
        )
        & 0x7FFFFFFF
    )


def add_marker(config: Config, marker_id: str, marker_value: str) -> None:
    with (
        maintenance_lock(config.data_dir),
        closing(open_existing(config.database)) as connection,
        connection,
    ):
        if inventory(connection) != ORDINARY:
            raise ValueError("unexpected ordinary inventory")
        value = _marker(marker_id, marker_value)
        connection.execute(f"PRAGMA user_version={value}")


def check_marker(config: Config, marker_id: str, marker_value: str) -> None:
    validate_store(config)
    with closing(open_existing(config.database, read_only=True)) as connection:
        if inventory(connection) != ORDINARY or connection.execute(
            "PRAGMA user_version"
        ).fetchone() != (_marker(marker_id, marker_value),):
            raise ValueError("synthetic marker mismatch")


def drop_marker(config: Config) -> None:
    with maintenance_lock(config.data_dir):
        validate_store(config)
        with closing(open_existing(config.database)) as connection, connection:
            connection.execute("PRAGMA user_version=0")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-disposable", action="store_true", required=True)
    parser.add_argument("operation", choices=("add", "read", "drop"))
    parser.add_argument("--marker-id", default="r001-synthetic-marker")
    parser.add_argument("--marker-value", default="r001-synthetic-persistence-value")
    args = parser.parse_args()
    config = Config.from_environment()
    if args.operation == "add":
        add_marker(config, args.marker_id, args.marker_value)
    elif args.operation == "read":
        check_marker(config, args.marker_id, args.marker_value)
        print("synthetic marker and installation verified")
    else:
        drop_marker(config)


if __name__ == "__main__":
    main()
