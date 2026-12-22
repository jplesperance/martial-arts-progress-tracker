from contextlib import closing
from dataclasses import replace

import pytest
from persistence_fixture import add_marker, drop_marker, read_marker

from martial_arts_tracker.db import ConflictError, initialize, open_existing, validate_store


def test_marker_survives_reopen_and_new_version(app_config) -> None:
    marker = ("test-marker", "synthetic-persistence-value")
    add_marker(app_config, *marker)
    replacement = replace(app_config, version="replacement")
    validate_store(replacement)
    assert read_marker(replacement, marker[0]) == marker
    with pytest.raises(ConflictError):
        initialize(replacement)
    assert read_marker(replacement, marker[0]) == marker
    drop_marker(replacement)
    with closing(open_existing(replacement.database)) as connection:
        assert connection.execute(
            "SELECT name FROM sqlite_schema WHERE type='table'"
        ).fetchall() == [("alembic_version",), ("installation",)]


def test_marker_does_not_modify_unexpected_schema(app_config) -> None:
    with closing(open_existing(app_config.database)) as connection, connection:
        connection.execute("CREATE TABLE unexpected (id INTEGER)")
    with pytest.raises(ValueError):
        add_marker(app_config, "marker", "value")
