from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.guardrail.value_objects.guardrail_scope import GuardrailScope


@dataclass(frozen=True)
class ListGuardrailsItem:
    id: UUID
    metric_id: UUID
    threshold: Decimal
    observation_window_seconds: int
    action: GuardrailAction
    scope: GuardrailScope
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class ListGuardrailsOutput:
    items: list[ListGuardrailsItem]
    limit: int
    offset: int
    total: int
