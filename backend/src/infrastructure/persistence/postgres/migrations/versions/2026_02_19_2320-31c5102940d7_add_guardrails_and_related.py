"""Add guardrails and related

Revision ID: 31c5102940d7
Revises: 8f2a7dbc72f0
Create Date: 2026-02-19 23:20:01.902186

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "31c5102940d7"
down_revision: str | Sequence[str] | None = "8f2a7dbc72f0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "guardrails",
        sa.Column("metric_id", sa.UUID(), nullable=False),
        sa.Column("threshold", sa.Numeric(), nullable=False),
        sa.Column("observation_window_seconds", sa.Integer(), nullable=False),
        sa.Column("action", sa.Enum("PAUSE", "ROLLBACK_TO_CONTROL", name="guardrailaction"), nullable=False),
        sa.Column("is_archived", sa.Boolean(), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["metric_id"], ["metrics.id"], name=op.f("fk_guardrails_metric_id_metrics")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_guardrails")),
    )
    op.create_table(
        "guardrail_triggers",
        sa.Column("guardrail_id", sa.UUID(), nullable=True),
        sa.Column("experiment_id", sa.UUID(), nullable=False),
        sa.Column("metric_id", sa.UUID(), nullable=False),
        sa.Column("threshold", sa.Numeric(), nullable=False),
        sa.Column("observation_window_seconds", sa.Integer(), nullable=False),
        sa.Column("action", sa.Enum("PAUSE", "ROLLBACK_TO_CONTROL", name="guardrailaction"), nullable=False),
        sa.Column("actual_metric_value", sa.Numeric(), nullable=False),
        sa.Column("triggered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["experiment_id"],
            ["experiments.id"],
            name=op.f("fk_guardrail_triggers_experiment_id_experiments"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["guardrail_id"],
            ["guardrails.id"],
            name=op.f("fk_guardrail_triggers_guardrail_id_guardrails"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["metric_id"], ["metrics.id"], name=op.f("fk_guardrail_triggers_metric_id_metrics"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_guardrail_triggers")),
    )
    op.create_index(op.f("ix_guardrail_triggers_triggered_at"), "guardrail_triggers", ["triggered_at"], unique=False)
    op.create_table(
        "revision_guardrails",
        sa.Column("revision_id", sa.UUID(), nullable=False),
        sa.Column("guardrail_id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["guardrail_id"],
            ["guardrails.id"],
            name=op.f("fk_revision_guardrails_guardrail_id_guardrails"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["revision_id"],
            ["experiment_revisions.id"],
            name=op.f("fk_revision_guardrails_revision_id_experiment_revisions"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("revision_id", "guardrail_id", name=op.f("pk_revision_guardrails")),
    )


def downgrade() -> None:
    op.drop_table("revision_guardrails")
    op.drop_index(op.f("ix_guardrail_triggers_triggered_at"), table_name="guardrail_triggers")
    op.drop_table("guardrail_triggers")
    op.drop_table("guardrails")
