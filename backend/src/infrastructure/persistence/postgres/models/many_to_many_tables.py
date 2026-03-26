from sqlalchemy import Column, ForeignKey, Table
from sqlalchemy.dialects.postgresql import UUID

from src.infrastructure.persistence.postgres.models.base import Base

revision_metrics = Table(
    "revision_metrics",
    Base.metadata,
    Column(
        "revision_id",
        UUID(as_uuid=True),
        ForeignKey("experiment_revisions.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "metric_id",
        UUID(as_uuid=True),
        ForeignKey("metrics.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)

revision_guardrails = Table(
    "revision_guardrails",
    Base.metadata,
    Column(
        "revision_id",
        UUID(as_uuid=True),
        ForeignKey("experiment_revisions.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "guardrail_id",
        UUID(as_uuid=True),
        ForeignKey("guardrails.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)

experiment_conflict_domains = Table(
    "experiment_conflict_domains",
    Base.metadata,
    Column(
        "experiment_id",
        UUID(as_uuid=True),
        ForeignKey("experiments.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "conflict_domain_id",
        UUID(as_uuid=True),
        ForeignKey("conflict_domains.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)

metric_required_events = Table(
    "metric_required_events",
    Base.metadata,
    Column(
        "metric_id",
        UUID(as_uuid=True),
        ForeignKey("metrics.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "event_id",
        UUID(as_uuid=True),
        ForeignKey("events.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)
