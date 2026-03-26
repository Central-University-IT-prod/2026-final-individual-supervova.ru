from __future__ import annotations

from typing import TYPE_CHECKING

from src.domain.user.exceptions.user import UserNotFoundError
from src.domain.user.value_objects.permission import Permission

if TYPE_CHECKING:
    from src.application.interfaces.uow import UnitOfWork
    from src.domain.user.value_objects.user_id import UserId


class DeactivateUserUsecase:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(self, initiator_id: UserId, target_user_id: UserId) -> None:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_USERS)

            target = await uow.users.get_by_id(target_user_id)
            if target is None:
                msg = f"User with id {target_user_id.value} not found"
                raise UserNotFoundError(msg)

            target.deactivate()
            await uow.users.save(target)
            await uow.commit()
