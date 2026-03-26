import uuid
from decimal import Decimal

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.guardrail.value_objects.guardrail_scope import GuardrailScope
from src.infrastructure.persistence.postgres.models.base import Base


class GuardrailModel(Base):
    __tablename__ = "guardrails"

    metric_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("metrics.id"))
    threshold: Mapped[Decimal]
    observation_window_seconds: Mapped[int]
    action: Mapped[GuardrailAction]
    scope: Mapped[GuardrailScope] = mapped_column(default=GuardrailScope.PER_VARIANT)
    is_archived: Mapped[bool] = mapped_column(default=False)
