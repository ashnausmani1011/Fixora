"""create provider SOS emergency alerts"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "aa12bb34cc56"
down_revision: str | Sequence[str] | None = "929caac267cd"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sos_alerts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("provider_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="open"),
        sa.Column("acknowledged_by", sa.Uuid(), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["provider_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["acknowledged_by"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sos_alerts_provider_id", "sos_alerts", ["provider_id"])
    op.create_index("ix_sos_alerts_status", "sos_alerts", ["status"])


def downgrade() -> None:
    op.drop_index("ix_sos_alerts_status", table_name="sos_alerts")
    op.drop_index("ix_sos_alerts_provider_id", table_name="sos_alerts")
    op.drop_table("sos_alerts")
