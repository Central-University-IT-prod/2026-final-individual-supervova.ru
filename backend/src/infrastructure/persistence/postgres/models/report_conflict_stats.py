import uuid

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy
from src.infrastructure.persistence.postgres.models.base import Base
from src.infrastructure.persistence.postgres.models.report import ReportModel


class ReportConflictPolicyStatsModel(Base):
    __tablename__ = "report_conflict_policy_stats"

    report_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"),
        index=True,
    )
    conflict_type: Mapped[ConflictPolicy]
    win_count: Mapped[int]
    lose_count: Mapped[int]

    report: Mapped[ReportModel] = relationship(back_populates="conflict_policy_stats")
