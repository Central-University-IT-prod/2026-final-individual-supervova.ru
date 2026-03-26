import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.infrastructure.persistence.postgres.models.base import Base


class GuardrailTriggerModel(Base):
    __tablename__ = "guardrail_triggers"

    guardrail_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("guardrails.id", ondelete="SET NULL"),
        nullable=True,
    )
    experiment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"),
    )
    metric_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("metrics.id", ondelete="CASCADE"),
    )
    threshold: Mapped[Decimal]
    observation_window_seconds: Mapped[int]
    action: Mapped[GuardrailAction]
    actual_metric_value: Mapped[Decimal]
    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
