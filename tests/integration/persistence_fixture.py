"""External fixture for an explicitly authorized disposable R001 database only."""

import argparse
from contextlib import closing

from martial_arts_tracker.config import Config
from martial_arts_tracker.db import maintenance_lock, open_existing, validate_store

ORDINARY = {("table", "installation"), ("table", "alembic_version")}
ISOLATED = ORDINARY | {("table", "r001_test_marker")}


def inventory(connection):
    return set(
        connection.execute("SELECT type, name FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'")
    )


def add_marker(config: Config, marker_id: str, marker_value: str) -> None:
    with maintenance_lock(config.data_dir):
        validate_store(config)
        with closing(open_existing(config.database)) as connection, connection:
            if inventory(connection) != ORDINARY:
                raise ValueError("unexpected ordinary inventory")
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                "CREATE TABLE r001_test_marker (marker_id TEXT PRIMARY KEY, marker_value TEXT NOT NULL)"
            )
            connection.execute(
                "INSERT INTO r001_test_marker VALUES (?, ?)", (marker_id, marker_value)
            )
            if inventory(connection) != ISOLATED:
                raise ValueError("unexpected isolated inventory")


def read_marker(config: Config, marker_id: str) -> tuple[str, str]:
    validate_store(config)
    with closing(open_existing(config.database, read_only=True)) as connection:
        if inventory(connection) != ISOLATED:
            raise ValueError("unexpected isolated inventory")
        rows = connection.execute(
            "SELECT marker_id, marker_value FROM r001_test_marker WHERE marker_id=?", (marker_id,)
        ).fetchall()
        if len(rows) != 1:
            raise ValueError("expected marker unavailable")
        return tuple(rows[0])


def drop_marker(config: Config) -> None:
    with maintenance_lock(config.data_dir):
        validate_store(config)
        with closing(open_existing(config.database)) as connection, connection:
            if inventory(connection) != ISOLATED:
                raise ValueError("unexpected isolated inventory")
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("DROP TABLE r001_test_marker")
            if inventory(connection) != ORDINARY:
                raise ValueError("unexpected ordinary inventory")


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
        if read_marker(config, args.marker_id) != (args.marker_id, args.marker_value):
            raise SystemExit("marker mismatch")
        print("synthetic marker and installation verified")
    else:
        drop_marker(config)


if __name__ == "__main__":
    main()
