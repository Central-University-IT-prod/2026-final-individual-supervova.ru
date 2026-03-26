from __future__ import annotations

from uuid6 import uuid7

from src.domain.common.value_objects.value_type import ValueType
from src.domain.event.entities import Event, EventParamSpec
from src.domain.event.value_objects.event_type_id import EventTypeId
from src.infrastructure.persistence.postgres.models.event import EventModel


def event_model_to_entity(model: EventModel) -> Event:
    params = _parse_required_params(model.required_params)
    return Event(
        id=EventTypeId(value=model.id),
        key=model.key,
        name=model.name,
        description=model.description,
        is_archived=model.is_archived,
        required_params=params,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def event_entity_to_model(entity: Event) -> EventModel:
    return EventModel(
        id=entity.id.value if entity.id else uuid7(),
        key=entity.key,
        name=entity.name,
        description=entity.description,
        is_archived=entity.is_archived,
        required_params=_dump_required_params(entity.required_params),
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )


def _parse_required_params(raw: dict | None) -> list[EventParamSpec]:
    if not raw:
        return []
    return [EventParamSpec(name=name, value_type=ValueType(value_type)) for name, value_type in raw.items()]


def _dump_required_params(params: list[EventParamSpec]) -> dict | None:
    if not params:
        return None
    return {param.name: param.value_type.value for param in params}
