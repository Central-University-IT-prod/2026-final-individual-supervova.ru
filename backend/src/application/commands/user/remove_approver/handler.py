from __future__ import annotations

from typing import TYPE_CHECKING

from src.domain.user.exceptions.user import InvalidUserDataError, UserNotFoundError
from src.domain.user.value_objects.permission import Permission
from src.domain.user.value_objects.role import UserRole

if TYPE_CHECKING:
    from src.application.commands.user.remove_approver.dto import RemoveApproverInput
    from src.application.interfaces.uow import UnitOfWork
    from src.domain.user.value_objects.user_id import UserId


class RemoveApproverUsecase:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(self, initiator_id: UserId, dto: RemoveApproverInput) -> None:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_USERS)

            target = await uow.users.get_by_id(dto.target_user_id)
            if target is None:
                msg = f"User with id {dto.target_user_id.value} not found"
                raise UserNotFoundError(msg)

            if UserRole.EXPERIMENTER not in target.roles:
                msg = "Can only remove approvers from users with experimenter role"
                raise InvalidUserDataError(msg)

            if dto.approver_id not in target.approver_group_ids:
                msg = f"Approver {dto.approver_id.value} is not in user's approver group"
                raise InvalidUserDataError(msg)

            target.approver_group_ids.discard(dto.approver_id)
            if target.default_min_approves and target.default_min_approves > len(target.approver_group_ids):
                target.default_min_approves = max(len(target.approver_group_ids), 1)

            await uow.users.save(target)
            await uow.commit()
