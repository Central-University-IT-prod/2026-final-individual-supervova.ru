from src.application.commands.event.update_event.dto import (
    UpdateEventInput,
    UpdateEventOutput,
)
from src.application.commands.event.update_event.mapper import entity_to_output
from src.application.interfaces.uow import UnitOfWork
from src.domain.common.value_objects.unset import UnsetType
from src.domain.event.exceptions import EventTypeNotFoundError
from src.domain.user.value_objects.permission import Permission
from src.domain.user.value_objects.user_id import UserId


class UpdateEventUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
    ) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        key: str,
        dto: UpdateEventInput,
    ) -> UpdateEventOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_EVENT_TYPES)
            event = await uow.events.get_by_key(key)
            if event is None:
                msg = f"Event type with key '{key}' not found"
                raise EventTypeNotFoundError(msg)

            if not isinstance(dto.name, UnsetType):
                event.set_name(dto.name)
            if not isinstance(dto.description, UnsetType):
                event.set_description(dto.description)
            if not isinstance(dto.is_archived, UnsetType):
                event.set_is_archived(dto.is_archived)
            await uow.events.save(event)
            await uow.commit()

        return entity_to_output(event)
