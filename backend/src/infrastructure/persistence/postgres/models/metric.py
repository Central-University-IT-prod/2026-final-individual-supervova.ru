import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.domain.metric.value_objects import AggregationUnit, ComputationType
from src.infrastructure.persistence.postgres.models.base import Base
from src.infrastructure.persistence.postgres.models.many_to_many_tables import (
    metric_required_events,
)

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.models.event import EventModel


class MetricModel(Base):
    __tablename__ = "metrics"

    key: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    description: Mapped[str | None] = mapped_column(default=None)
    computation_type: Mapped[ComputationType]
    aggregation_unit: Mapped[AggregationUnit]
    event_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("events.id"),
    )
    denominator_event_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("events.id"),
        nullable=True,
    )
    percentile_value: Mapped[float | None] = mapped_column(default=None)
    event_field_key: Mapped[str | None] = mapped_column(default=None)
    denominator_event_field_key: Mapped[str | None] = mapped_column(default=None)

    event: Mapped["EventModel"] = relationship(foreign_keys=[event_id])
    denominator_event: Mapped["EventModel | None"] = relationship(foreign_keys=[denominator_event_id])

    required_events: Mapped[list["EventModel"]] = relationship(
        secondary=metric_required_events,
    )
