from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime, timedelta
    from decimal import Decimal

    from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
    from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
    from src.domain.metric.value_objects.metric_id import MetricId


@dataclass(frozen=True)
class GuardrailTriggerRecord:
    guardrail_id: GuardrailId | None
    metric_id: MetricId
    threshold: Decimal
    observation_window: timedelta
    action: GuardrailAction
    actual_metric_value: Decimal
    triggered_at: datetime
