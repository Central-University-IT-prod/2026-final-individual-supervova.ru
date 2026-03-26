from datetime import timedelta

from src.application.commands.guardrail.create_guardrail.dto import (
    CreateGuardrailInput,
    CreateGuardrailOutput,
)
from src.domain.guardrail.entities.guardrail import Guardrail
from src.domain.guardrail.value_objects.observation_window import ObservationWindow
from src.domain.metric.value_objects.metric_id import MetricId


def input_to_entity(dto: CreateGuardrailInput) -> Guardrail:
    return Guardrail(
        id=None,
        metric_id=MetricId(value=dto.metric_id),
        threshold=dto.threshold,
        observation_window=ObservationWindow(window=timedelta(seconds=dto.observation_window_seconds)),
        action=dto.action,
        scope=dto.scope,
    )


def entity_to_output(entity: Guardrail) -> CreateGuardrailOutput:
    return CreateGuardrailOutput(
        id=entity.id.value,  # type: ignore[union-attr]
        metric_id=entity.metric_id.value,
        threshold=entity.threshold,
        observation_window_seconds=int(entity.observation_window.window.total_seconds()),
        action=entity.action,
        scope=entity.scope,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
