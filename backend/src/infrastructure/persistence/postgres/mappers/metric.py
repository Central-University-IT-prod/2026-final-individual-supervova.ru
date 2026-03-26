from __future__ import annotations

from uuid6 import uuid7

from src.domain.event.value_objects.event_type_id import EventTypeId
from src.domain.metric.entities import Metric
from src.domain.metric.value_objects.event_computation_settings import (
    EventComputationSettings,
)
from src.domain.metric.value_objects.metric_id import MetricId
from src.infrastructure.persistence.postgres.models.metric import MetricModel


def metric_model_to_entity(model: MetricModel) -> Metric:
    return Metric(
        id=MetricId(value=model.id),
        key=model.key,
        name=model.name,
        description=model.description,
        computation_type=model.computation_type,
        aggregation_unit=model.aggregation_unit,
        computation_settings=EventComputationSettings(
            event_id=EventTypeId(value=model.event_id),
            denominator_event_id=(
                EventTypeId(value=model.denominator_event_id) if model.denominator_event_id else None
            ),
            require_events_ids={EventTypeId(value=ev.id) for ev in model.required_events},
            percentile_value=model.percentile_value,
            event_field_key=model.event_field_key,
            denominator_event_field_key=model.denominator_event_field_key,
        ),
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def metric_entity_to_model(entity: Metric) -> MetricModel:
    return MetricModel(
        id=entity.id.value if entity.id else uuid7(),
        key=entity.key,
        name=entity.name,
        description=entity.description,
        computation_type=entity.computation_type,
        aggregation_unit=entity.aggregation_unit,
        event_id=entity.computation_settings.event_id.value,
        denominator_event_id=(
            entity.computation_settings.denominator_event_id.value
            if entity.computation_settings.denominator_event_id
            else None
        ),
        percentile_value=entity.computation_settings.percentile_value,
        event_field_key=entity.computation_settings.event_field_key,
        denominator_event_field_key=entity.computation_settings.denominator_event_field_key,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
