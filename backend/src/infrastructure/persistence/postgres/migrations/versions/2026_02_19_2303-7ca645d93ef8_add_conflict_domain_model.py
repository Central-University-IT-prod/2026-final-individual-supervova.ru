"""Add conflict domain model

Revision ID: 7ca645d93ef8
Revises: c077a002a1aa
Create Date: 2026-02-19 23:03:36.198327

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7ca645d93ef8"
down_revision: str | Sequence[str] | None = "c077a002a1aa"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "conflict_domains",
        sa.Column("name", sa.String(), nullable=False),
        sa.Column(
            "policy", sa.Enum("MUTUAL_EXCLUSION", "PRIORITY_TIERS", "BID_BASED", name="conflictpolicy"), nullable=False
        ),
        sa.Column("description", sa.String(), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_conflict_domains")),
        sa.UniqueConstraint("name", name=op.f("uq_conflict_domains_name")),
    )


def downgrade() -> None:
    op.drop_table("conflict_domains")
