from src.application.commands.event.create_event.dto import (
    CreateEventInput,
    CreateEventOutput,
)
from src.domain.event.entities import Event


def input_to_entity(dto: CreateEventInput) -> Event:
    return Event(
        id=None,
        key=dto.key,
        name=dto.name,
        description=dto.description,
    )


def entity_to_output(entity: Event) -> CreateEventOutput:
    return CreateEventOutput(
        id=entity.id.value,  # type: ignore[union-attr]
        key=entity.key,
        name=entity.name,
        description=entity.description,
        is_archived=entity.is_archived,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
