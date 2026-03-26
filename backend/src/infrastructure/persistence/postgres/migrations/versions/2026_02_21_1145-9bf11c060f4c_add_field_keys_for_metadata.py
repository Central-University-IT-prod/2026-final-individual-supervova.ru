"""Add field keys for metadata

Revision ID: 9bf11c060f4c
Revises: 557823e9927d
Create Date: 2026-02-21 11:45:04.161577

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "9bf11c060f4c"
down_revision: str | Sequence[str] | None = "557823e9927d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("events", sa.Column("required_params", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column("metrics", sa.Column("event_field_key", sa.String(), nullable=True))
    op.add_column("metrics", sa.Column("denominator_event_field_key", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("metrics", "denominator_event_field_key")
    op.drop_column("metrics", "event_field_key")
    op.drop_column("events", "required_params")
