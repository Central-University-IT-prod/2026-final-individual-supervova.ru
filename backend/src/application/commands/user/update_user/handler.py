from src.application.commands.user.update_user.dto import UpdateUserInput, UpdateUserOutput
from src.application.commands.user.update_user.mapper import entity_to_output
from src.application.interfaces.uow import UnitOfWork
from src.domain.user.exceptions.user import UserNotFoundError
from src.domain.user.value_objects.permission import Permission
from src.domain.user.value_objects.user_id import UserId


class UpdateUserUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
    ) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        dto: UpdateUserInput,
    ) -> UpdateUserOutput:
        is_self_edit = initiator_id == dto.target_user_id
        async with self._uow as uow:
            if not is_self_edit:
                await uow.users.ensure_permission(initiator_id, Permission.MANAGE_USERS)
            target = await uow.users.get_by_id(dto.target_user_id)
            if target is None:
                msg = f"User with id {dto.target_user_id} not found"
                raise UserNotFoundError(msg)

            if dto.full_name is not None or dto.metadata is not None or dto.username is not None:
                target.update_profile(
                    full_name=dto.full_name,
                    metadata=dto.metadata,
                    username=dto.username,
                )

            await uow.users.save(target)
            await uow.commit()

        return entity_to_output(target)
