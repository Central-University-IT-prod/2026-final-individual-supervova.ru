import uuid
from decimal import Decimal

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.persistence.postgres.models.base import Base
from src.infrastructure.persistence.postgres.models.report import ReportModel


class ReportMetricResultModel(Base):
    __tablename__ = "report_metric_results"

    report_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"),
        index=True,
    )
    metric_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("metrics.id", ondelete="CASCADE"),
    )
    variant_id: Mapped[uuid.UUID | None] = mapped_column(index=True, nullable=True)
    value: Mapped[Decimal | None]

    report: Mapped[ReportModel] = relationship(back_populates="metric_results")
