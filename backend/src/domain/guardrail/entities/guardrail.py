from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING

from src.domain.common.base import BaseEntity
from src.domain.guardrail.exceptions import InvalidGuardrailDataError
from src.domain.guardrail.value_objects.guardrail_scope import GuardrailScope

if TYPE_CHECKING:
    from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
    from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
    from src.domain.guardrail.value_objects.observation_window import ObservationWindow
    from src.domain.metric.value_objects.metric_id import MetricId

GUARDRAIL_THRESHOLD_MIN = Decimal(0)


@dataclass
class Guardrail(BaseEntity):
    id: GuardrailId | None
    metric_id: MetricId
    threshold: Decimal
    observation_window: ObservationWindow
    action: GuardrailAction
    scope: GuardrailScope = GuardrailScope.PER_VARIANT
    is_archived: bool = False

    def __post_init__(self) -> None:
        self._validate_threshold()

    def _validate_threshold(self) -> None:
        if self.threshold <= GUARDRAIL_THRESHOLD_MIN:
            msg = "Guardrail threshold must be greater than 0"
            raise InvalidGuardrailDataError(msg)

    def update_threshold(self, threshold: Decimal) -> None:
        if threshold <= GUARDRAIL_THRESHOLD_MIN:
            msg = "Guardrail threshold must be greater than 0"
            raise InvalidGuardrailDataError(msg)
        self.threshold = threshold
        self._touch()

    def update_observation_window(self, observation_window: ObservationWindow) -> None:
        self.observation_window = observation_window
        self._touch()

    def update_action(self, action: GuardrailAction) -> None:
        self.action = action
        self._touch()

    def archive(self) -> None:
        self.is_archived = True
        self._touch()
