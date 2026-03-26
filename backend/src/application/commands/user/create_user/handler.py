from __future__ import annotations

from typing import TYPE_CHECKING

from src.application.commands.user.create_user.mapper import entity_to_output, input_to_entity
from src.domain.user.value_objects.password import Password
from src.domain.user.value_objects.permission import Permission
from src.domain.user.value_objects.role import UserRole

if TYPE_CHECKING:
    from src.application.commands.user.create_user.dto import CreateUserInput, CreateUserOutput
    from src.application.interfaces.password_hasher import PasswordHasher
    from src.application.interfaces.uow import UnitOfWork
    from src.domain.user.value_objects.user_id import UserId


DEFAULT_APPROVER_GROUP_LIMIT = 5


class CreateUserUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
        password_hasher: PasswordHasher,
    ) -> None:
        self._uow = uow
        self._password_hasher = password_hasher

    async def execute(
        self,
        initiator_id: UserId,
        dto: CreateUserInput,
    ) -> CreateUserOutput:
        password = Password(dto.password)
        hashed_password = self._password_hasher.hash(password.value)
        user = input_to_entity(dto, hashed_password)

        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_USERS)

            if UserRole.EXPERIMENTER in user.roles and user.approver_group_ids:
                await uow.users.validate_group(user.approver_group_ids)

            if UserRole.EXPERIMENTER in user.roles and not user.approver_group_ids:
                approvers = await uow.users.get_approvers_with_least_load(
                    limit=DEFAULT_APPROVER_GROUP_LIMIT,
                )
                ids = {approver.id for approver in approvers if approver.id is not None and approver.id != user.id}
                user.approver_group_ids = ids
                user.default_min_approves = min(DEFAULT_APPROVER_GROUP_LIMIT, len(ids)) if ids else 1

            await uow.users.save(user)
            await uow.commit()

        return entity_to_output(user)
