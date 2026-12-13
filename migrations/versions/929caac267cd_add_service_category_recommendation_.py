"""add service category recommendation metadata"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "929caac267cd"
down_revision: str | Sequence[str] | None = "87c68ae436b5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "service_categories",
        sa.Column("description", sa.Text(), nullable=True),
    )
    op.add_column(
        "service_categories",
        sa.Column("keywords", sa.JSON(), nullable=True),
    )

    op.execute(
        sa.text(
            "UPDATE service_categories "
            "SET keywords = '[]' "
            "WHERE keywords IS NULL"
        )
    )

    op.alter_column(
        "service_categories",
        "keywords",
        existing_type=sa.JSON(),
        nullable=False,
    )


def downgrade() -> None:
    op.drop_column("service_categories", "keywords")
    op.drop_column("service_categories", "description")
