"""Add is_rolling_back field for experiment

Revision ID: 07f94420cfc7
Revises: 9bf11c060f4c
Create Date: 2026-02-22 22:23:09.389630

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "07f94420cfc7"
down_revision: str | Sequence[str] | None = "9bf11c060f4c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("experiment_revisions", sa.Column("is_rolling_back", sa.Boolean(), nullable=False))


def downgrade() -> None:
    op.drop_column("experiment_revisions", "is_rolling_back")
