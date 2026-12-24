"""Serving and local account operations share only the maintenance lock."""

from pathlib import Path

import pytest

from martial_arts_tracker.db import ConflictError, maintenance_lock, serve_lock


def test_serve_and_account_lock_exclude_only_exclusive_maintenance(tmp_path: Path) -> None:
    with serve_lock(tmp_path):
        with (
            maintenance_lock(tmp_path, shared=True),
            pytest.raises(ConflictError),
            maintenance_lock(tmp_path),
        ):
            pytest.fail("maintenance acquired during serving")
        with pytest.raises(ConflictError), serve_lock(tmp_path):
            pytest.fail("second server acquired the serve lock")
    with maintenance_lock(tmp_path), pytest.raises(ConflictError), serve_lock(tmp_path):
        pytest.fail("server acquired during exclusive maintenance")
