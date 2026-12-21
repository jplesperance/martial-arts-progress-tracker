"""Initial R001 installation schema."""

import sqlalchemy as sa
from alembic import op

revision = "0001_foundation"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "installation",
        sa.Column("singleton_id", sa.Integer(), primary_key=True),
        sa.Column("installation_id", sa.Text(), nullable=False, unique=True),
        sa.Column("initialized_at", sa.Text(), nullable=False),
        sa.CheckConstraint("singleton_id = 1", name="ck_installation_singleton"),
    )


def downgrade() -> None:
    raise RuntimeError("destructive downgrade is unsupported")
