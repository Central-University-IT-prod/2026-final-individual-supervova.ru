"""Add experiment model and related

Revision ID: 8f2a7dbc72f0
Revises: 17fbbcd0b7a9
Create Date: 2026-02-19 23:14:57.696566

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "8f2a7dbc72f0"
down_revision: str | Sequence[str] | None = "17fbbcd0b7a9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "experiments",
        sa.Column("feature_flag_id", sa.UUID(), nullable=False),
        sa.Column("owner_id", sa.UUID(), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("bid", sa.Numeric(), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["feature_flag_id"], ["feature_flags.id"], name=op.f("fk_experiments_feature_flag_id_feature_flags")
        ),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name=op.f("fk_experiments_owner_id_users")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_experiments")),
    )
    op.create_table(
        "experiment_conflict_domains",
        sa.Column("experiment_id", sa.UUID(), nullable=False),
        sa.Column("conflict_domain_id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["conflict_domain_id"],
            ["conflict_domains.id"],
            name=op.f("fk_experiment_conflict_domains_conflict_domain_id_conflict_domains"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["experiment_id"],
            ["experiments.id"],
            name=op.f("fk_experiment_conflict_domains_experiment_id_experiments"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("experiment_id", "conflict_domain_id", name=op.f("pk_experiment_conflict_domains")),
    )
    op.create_table(
        "experiment_revisions",
        sa.Column("experiment_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("config_version", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "DRAFT",
                "IN_REVIEW",
                "APPROVED",
                "REJECTED",
                "RUNNING",
                "PAUSED",
                "COMPLETED",
                "ARCHIVED",
                name="experimentstatus",
            ),
            nullable=False,
        ),
        sa.Column("audience_share", sa.Numeric(), nullable=False),
        sa.Column("description", sa.String(), nullable=True),
        sa.Column("primary_metric_id", sa.UUID(), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["experiment_id"], ["experiments.id"], name=op.f("fk_experiment_revisions_experiment_id_experiments")
        ),
        sa.ForeignKeyConstraint(
            ["primary_metric_id"], ["metrics.id"], name=op.f("fk_experiment_revisions_primary_metric_id_metrics")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_experiment_revisions")),
    )
    op.create_table(
        "experiment_reviews",
        sa.Column("experiment_revision_id", sa.UUID(), nullable=False),
        sa.Column("action", sa.Enum("APPROVED", "REQUEST_CHANGES", "REJECTED", name="reviewaction"), nullable=False),
        sa.Column("approver_id", sa.UUID(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["approver_id"], ["users.id"], name=op.f("fk_experiment_reviews_approver_id_users")),
        sa.ForeignKeyConstraint(
            ["experiment_revision_id"],
            ["experiment_revisions.id"],
            name=op.f("fk_experiment_reviews_experiment_revision_id_experiment_revisions"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_experiment_reviews")),
    )
    op.create_table(
        "revision_metrics",
        sa.Column("revision_id", sa.UUID(), nullable=False),
        sa.Column("metric_id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["metric_id"], ["metrics.id"], name=op.f("fk_revision_metrics_metric_id_metrics"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["revision_id"],
            ["experiment_revisions.id"],
            name=op.f("fk_revision_metrics_revision_id_experiment_revisions"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("revision_id", "metric_id", name=op.f("pk_revision_metrics")),
    )
    op.create_table(
        "targeting_rules",
        sa.Column("revision_id", sa.UUID(), nullable=False),
        sa.Column("raw", sa.Text(), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["revision_id"],
            ["experiment_revisions.id"],
            name=op.f("fk_targeting_rules_revision_id_experiment_revisions"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_targeting_rules")),
        sa.UniqueConstraint("revision_id", name=op.f("uq_targeting_rules_revision_id")),
    )
    op.create_table(
        "variants",
        sa.Column("revision_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("value", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("weight", sa.Numeric(), nullable=False),
        sa.Column("is_control", sa.Boolean(), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["revision_id"],
            ["experiment_revisions.id"],
            name=op.f("fk_variants_revision_id_experiment_revisions"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_variants")),
    )
    op.create_table(
        "completion_decisions",
        sa.Column("experiment_id", sa.UUID(), nullable=False),
        sa.Column(
            "reason", sa.Enum("ROLLOUT_WINNER", "ROLLBACK", "NO_EFFECT", name="completionreason"), nullable=False
        ),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("winner_variant_id", sa.UUID(), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["experiment_id"],
            ["experiments.id"],
            name=op.f("fk_completion_decisions_experiment_id_experiments"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["winner_variant_id"],
            ["variants.id"],
            name=op.f("fk_completion_decisions_winner_variant_id_variants"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_completion_decisions")),
        sa.UniqueConstraint("experiment_id", name=op.f("uq_completion_decisions_experiment_id")),
    )


def downgrade() -> None:
    op.drop_table("completion_decisions")
    op.drop_table("variants")
    op.drop_table("targeting_rules")
    op.drop_table("revision_metrics")
    op.drop_table("experiment_reviews")
    op.drop_table("experiment_revisions")
    op.drop_table("experiment_conflict_domains")
    op.drop_table("experiments")
