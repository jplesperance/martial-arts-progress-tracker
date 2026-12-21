from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from martial_arts_tracker.config import Config
from martial_arts_tracker.db import ConflictError, initialize, validate_store


def test_init_no_clobber(tmp_path: Path) -> None:
    cfg = Config(tmp_path, "cdbd829b-2578-4fe4-8d30-1b3d26cb984b", "172.31.80.2", "test")
    initialize(cfg)
    before = cfg.database.read_bytes()
    with pytest.raises(ConflictError):
        initialize(cfg)
    assert cfg.database.read_bytes() == before


def test_concurrent_init_one_winner(tmp_path: Path) -> None:
    cfg = Config(tmp_path, "cdbd829b-2578-4fe4-8d30-1b3d26cb984b", "172.31.80.2", "test")

    def attempt() -> bool:
        try:
            initialize(cfg)
            return True
        except ConflictError:
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sum(pool.map(lambda _: attempt(), range(2))) == 1
    validate_store(cfg)
