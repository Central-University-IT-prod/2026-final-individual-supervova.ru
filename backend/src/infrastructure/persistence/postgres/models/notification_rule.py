from __future__ import annotations

import uuid
from datetime import time
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Time
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.persistence.postgres.models.base import Base

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.models.experiment import ExperimentModel


class NotificationRuleSeverityFilterModel(Base):
    __tablename__ = "notification_rule_severity_filters"

    rule_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("notification_rules.id", ondelete="CASCADE"),
        index=True,
    )
    severity: Mapped[str]


class NotificationRuleMetricFilterModel(Base):
    __tablename__ = "notification_rule_metric_filters"

    rule_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("notification_rules.id", ondelete="CASCADE"),
        index=True,
    )
    metric_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("metrics.id"),
        index=True,
    )


class NotificationRuleEnvironmentFilterModel(Base):
    __tablename__ = "notification_rule_environment_filters"

    rule_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("notification_rules.id", ondelete="CASCADE"),
        index=True,
    )
    environment: Mapped[str]


class NotificationRuleModel(Base):
    __tablename__ = "notification_rules"

    name: Mapped[str]
    triggers: Mapped[list[str]] = mapped_column(ARRAY(String))
    channel_type: Mapped[str]
    recipient: Mapped[str]
    experiment_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("experiments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    rate_limit_seconds: Mapped[int] = mapped_column(default=0)
    message_template: Mapped[str | None] = mapped_column(nullable=True)
    batch_window_seconds: Mapped[int | None] = mapped_column(nullable=True)
    time_window_start: Mapped[time | None] = mapped_column(Time(timezone=False), nullable=True)
    time_window_end: Mapped[time | None] = mapped_column(Time(timezone=False), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)

    experiment: Mapped[ExperimentModel | None] = relationship(lazy="selectin")

    severity_filters: Mapped[list[NotificationRuleSeverityFilterModel]] = relationship(
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    metric_filters: Mapped[list[NotificationRuleMetricFilterModel]] = relationship(
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    environment_filters: Mapped[list[NotificationRuleEnvironmentFilterModel]] = relationship(
        cascade="all, delete-orphan",
        lazy="selectin",
    )
