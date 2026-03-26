from __future__ import annotations

from typing import TYPE_CHECKING

from src.domain.user.exceptions.user import InvalidUserDataError, UserNotFoundError
from src.domain.user.value_objects.permission import Permission
from src.domain.user.value_objects.role import UserRole

if TYPE_CHECKING:
    from src.application.commands.user.add_approver.dto import AddApproverInput
    from src.application.interfaces.uow import UnitOfWork
    from src.domain.user.value_objects.user_id import UserId


class AddApproverUsecase:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(self, initiator_id: UserId, dto: AddApproverInput) -> None:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_USERS)

            target = await uow.users.get_by_id(dto.target_user_id)
            if target is None:
                msg = f"User with id {dto.target_user_id.value} not found"
                raise UserNotFoundError(msg)

            if UserRole.EXPERIMENTER not in target.roles:
                msg = "Can only add approvers for users with experimenter role"
                raise InvalidUserDataError(msg)

            await uow.users.validate_group({dto.approver_id})

            target.approver_group_ids.add(dto.approver_id)
            if target.default_min_approves is None:
                target.default_min_approves = 1

            await uow.users.save(target)
            await uow.commit()
