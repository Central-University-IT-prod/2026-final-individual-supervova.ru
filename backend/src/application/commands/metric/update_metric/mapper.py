from src.application.commands.metric.update_metric.dto import UpdateMetricOutput
from src.application.queries.metric.common_dto import EventComputationSettingsDto
from src.domain.metric.entities import Metric


def entity_to_output(entity: Metric) -> UpdateMetricOutput:
    return UpdateMetricOutput(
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
