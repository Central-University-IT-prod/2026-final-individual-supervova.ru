from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.guardrail.value_objects.guardrail_scope import GuardrailScope


@dataclass(frozen=True)
class CreateGuardrailInput:
    metric_id: UUID
    threshold: Decimal
    observation_window_seconds: int
    action: GuardrailAction
    scope: GuardrailScope = GuardrailScope.PER_VARIANT


@dataclass(frozen=True)
class CreateGuardrailOutput:
    id: UUID
    metric_id: UUID
    threshold: Decimal
    observation_window_seconds: int
    action: GuardrailAction
    scope: GuardrailScope
    created_at: datetime
    updated_at: datetime
