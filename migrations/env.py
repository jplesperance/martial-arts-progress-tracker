"""Allow only controlled writable migrations or read-only schema comparison."""

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from martial_arts_tracker.config import Config
from martial_arts_tracker.db import METADATA, open_existing, validate_store


def run() -> None:
    if context.is_offline_mode():
        raise RuntimeError("offline migrations are unavailable")
    supplied = context.config.attributes.get("connection")
    if supplied is not None:
        context.configure(connection=supplied, target_metadata=METADATA)
        with context.begin_transaction():
            context.run_migrations()
        return
    profile = Config.from_environment()
    validate_store(profile)
    engine = create_engine(
        "sqlite://",
        creator=lambda: open_existing(profile.database, read_only=True),
        poolclass=NullPool,
    )
    try:
        with engine.connect() as conn:
            context.configure(connection=conn, target_metadata=METADATA)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run()
