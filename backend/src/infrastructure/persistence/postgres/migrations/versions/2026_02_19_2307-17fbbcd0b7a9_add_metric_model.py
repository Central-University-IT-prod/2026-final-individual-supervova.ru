"""Add metric model

Revision ID: 17fbbcd0b7a9
Revises: 7ca645d93ef8
Create Date: 2026-02-19 23:07:35.985523

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "17fbbcd0b7a9"
down_revision: str | Sequence[str] | None = "7ca645d93ef8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "metrics",
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=True),
        sa.Column(
            "computation_type",
            sa.Enum("COUNT", "SUM", "RATE", "AVG", "PERCENTILE", "MAX", "MIN", name="computationtype"),
            nullable=False,
        ),
        sa.Column("aggregation_unit", sa.Enum("EVENT", "SUBJECT", name="aggregationunit"), nullable=False),
        sa.Column("event_id", sa.UUID(), nullable=False),
        sa.Column("denominator_event_id", sa.UUID(), nullable=True),
        sa.Column("percentile_value", sa.Float(), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["denominator_event_id"], ["events.id"], name=op.f("fk_metrics_denominator_event_id_events")
        ),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], name=op.f("fk_metrics_event_id_events")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_metrics")),
        sa.UniqueConstraint("key", name=op.f("uq_metrics_key")),
    )
    op.create_table(
        "metric_required_events",
        sa.Column("metric_id", sa.UUID(), nullable=False),
        sa.Column("event_id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["event_id"], ["events.id"], name=op.f("fk_metric_required_events_event_id_events"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["metric_id"], ["metrics.id"], name=op.f("fk_metric_required_events_metric_id_metrics"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("metric_id", "event_id", name=op.f("pk_metric_required_events")),
    )


def downgrade() -> None:
    op.drop_table("metric_required_events")
    op.drop_table("metrics")
