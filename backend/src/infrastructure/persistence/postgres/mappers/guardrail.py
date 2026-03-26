from __future__ import annotations

from datetime import timedelta

from uuid6 import uuid7

from src.domain.guardrail.entities.guardrail import Guardrail
from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
from src.domain.guardrail.value_objects.observation_window import ObservationWindow
from src.domain.metric.value_objects.metric_id import MetricId
from src.infrastructure.persistence.postgres.models.guardrail import GuardrailModel


def guardrail_model_to_entity(model: GuardrailModel) -> Guardrail:
    return Guardrail(
        id=GuardrailId(value=model.id),
        metric_id=MetricId(value=model.metric_id),
        threshold=model.threshold,
        observation_window=ObservationWindow(
            window=timedelta(seconds=model.observation_window_seconds),
        ),
        action=model.action,
        scope=model.scope,
        is_archived=model.is_archived,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def guardrail_entity_to_model(entity: Guardrail) -> GuardrailModel:
    return GuardrailModel(
        id=entity.id.value if entity.id else uuid7(),
        metric_id=entity.metric_id.value,
        threshold=entity.threshold,
        observation_window_seconds=int(entity.observation_window.window.total_seconds()),
        action=entity.action,
        scope=entity.scope,
        is_archived=entity.is_archived,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
