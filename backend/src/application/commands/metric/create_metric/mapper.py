from src.application.commands.metric.create_metric.dto import (
    CreateMetricInput,
    CreateMetricOutput,
)
from src.application.queries.metric.common_dto import EventComputationSettingsDto
from src.domain.event.value_objects.event_type_id import EventTypeId
from src.domain.metric.entities import Metric
from src.domain.metric.value_objects.event_computation_settings import (
    EventComputationSettings,
)


def input_to_entity(dto: CreateMetricInput) -> Metric:
    return Metric(
        id=None,
        key=dto.key,
        name=dto.name,
        computation_type=dto.computation_type,
        aggregation_unit=dto.aggregation_unit,
        computation_settings=EventComputationSettings(
            event_id=EventTypeId(value=dto.computation_settings.event_id),
            denominator_event_id=(
                EventTypeId(value=dto.computation_settings.denominator_event_id)
                if dto.computation_settings.denominator_event_id
                else None
            ),
            require_events_ids={EventTypeId(value=eid) for eid in dto.computation_settings.require_events_ids},
            percentile_value=dto.computation_settings.percentile_value,
            event_field_key=dto.computation_settings.event_field_key,
            denominator_event_field_key=dto.computation_settings.denominator_event_field_key,
        ),
        description=dto.description,
    )


def entity_to_output(entity: Metric) -> CreateMetricOutput:
    return CreateMetricOutput(
        id=entity.id.value,  # type: ignore[union-attr]
        key=entity.key,
        name=entity.name,
        computation_type=entity.computation_type,
        aggregation_unit=entity.aggregation_unit,
        computation_settings=EventComputationSettingsDto(
            event_id=entity.computation_settings.event_id.value,
            denominator_event_id=(
                entity.computation_settings.denominator_event_id.value
                if entity.computation_settings.denominator_event_id
                else None
            ),
            require_events_ids=tuple(eid.value for eid in entity.computation_settings.require_events_ids),
            percentile_value=entity.computation_settings.percentile_value,
            event_field_key=entity.computation_settings.event_field_key,
            denominator_event_field_key=entity.computation_settings.denominator_event_field_key,
        ),
        description=entity.description,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
