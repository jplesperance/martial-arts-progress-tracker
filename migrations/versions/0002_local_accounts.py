"""Add the account-state schema before guarded initialization."""

import sqlalchemy as sa
from alembic import op

revision = "0002_local_accounts"
down_revision = "0001_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "account_state",
        sa.Column("singleton_id", sa.Integer(), primary_key=True),
        sa.Column("format_version", sa.Integer(), nullable=False),
        sa.Column("payload", sa.LargeBinary(), nullable=False),
        sa.Column("mac", sa.LargeBinary(), nullable=False),
        sa.CheckConstraint("singleton_id = 1", name="ck_account_state_singleton"),
        sa.CheckConstraint("format_version = 1", name="ck_account_state_version"),
        sa.CheckConstraint("length(payload) BETWEEN 1 AND 16384", name="ck_account_state_payload"),
        sa.CheckConstraint("length(mac) = 32", name="ck_account_state_mac"),
    )


def downgrade() -> None:
    raise RuntimeError("destructive downgrade is unsupported")
