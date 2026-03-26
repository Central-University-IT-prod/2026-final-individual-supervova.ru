from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.guardrail.value_objects.guardrail_scope import GuardrailScope


@dataclass(frozen=True)
class UpdateGuardrailInput:
    guardrail_id: UUID
    threshold: Decimal | None = None
    observation_window_seconds: int | None = None
    action: GuardrailAction | None = None


@dataclass(frozen=True)
class UpdateGuardrailOutput:
    id: UUID
    metric_id: UUID
    threshold: Decimal
    observation_window_seconds: int
    action: GuardrailAction
    scope: GuardrailScope
    created_at: datetime
    updated_at: datetime
