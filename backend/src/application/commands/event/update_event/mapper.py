from src.application.commands.event.update_event.dto import UpdateEventOutput
from src.domain.event.entities import Event


def entity_to_output(entity: Event) -> UpdateEventOutput:
    return UpdateEventOutput(
        id=entity.id.value,  # type: ignore[union-attr]
        key=entity.key,
        name=entity.name,
        description=entity.description,
        is_archived=entity.is_archived,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
