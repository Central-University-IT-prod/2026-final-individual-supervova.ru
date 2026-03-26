from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.persistence.postgres.models.base import Base

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.models.report_conflict_stats import (
        ReportConflictPolicyStatsModel,
    )
    from src.infrastructure.persistence.postgres.models.report_metric_result import (
        ReportMetricResultModel,
    )


class ReportModel(Base):
    __tablename__ = "reports"

    experiment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"),
        index=True,
    )
    observation_from: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    observation_to: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    metric_results: Mapped[list[ReportMetricResultModel]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
    )
    conflict_policy_stats: Mapped[list[ReportConflictPolicyStatsModel]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
    )
