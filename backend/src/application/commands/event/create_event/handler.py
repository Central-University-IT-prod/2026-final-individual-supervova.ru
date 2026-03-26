from src.application.commands.event.create_event.dto import (
    CreateEventInput,
    CreateEventOutput,
)
from src.application.commands.event.create_event.mapper import (
    entity_to_output,
    input_to_entity,
)
from src.application.interfaces.uow import UnitOfWork
from src.domain.user.value_objects.permission import Permission
from src.domain.user.value_objects.user_id import UserId


class CreateEventUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
    ) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        dto: CreateEventInput,
    ) -> CreateEventOutput:
        event = input_to_entity(dto)

        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_EVENT_TYPES)
            result = await uow.events.save(event)
            await uow.commit()

        return entity_to_output(result)
