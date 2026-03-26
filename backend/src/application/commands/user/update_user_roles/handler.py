from __future__ import annotations

from typing import TYPE_CHECKING

from src.application.commands.user.update_user_roles.mapper import entity_to_output
from src.domain.common.value_objects.unset import UnsetType
from src.domain.user.exceptions import InvalidUserDataError
from src.domain.user.exceptions.user import UserNotFoundError
from src.domain.user.value_objects.permission import Permission
from src.domain.user.value_objects.role import UserRole

if TYPE_CHECKING:
    from src.application.commands.user.update_user_roles.dto import (
        UpdateUserRolesInput,
        UpdateUserRolesOutput,
    )
    from src.application.interfaces.uow import UnitOfWork
    from src.domain.user.entities import User
    from src.domain.user.value_objects.user_id import UserId


class UpdateUserRolesUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
    ) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        dto: UpdateUserRolesInput,
    ) -> UpdateUserRolesOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_USERS)

            target = await uow.users.get_by_id(dto.target_user_id)
            if target is None:
                msg = f"User with id {dto.target_user_id} not found"
                raise UserNotFoundError(msg)

            roles_passed = not isinstance(dto.roles, UnsetType)
            default_passed = not isinstance(dto.default_min_approves, UnsetType)
            approver_passed = not isinstance(dto.approver_group_ids, UnsetType)

            if roles_passed:
                await self._apply_roles_update(uow, target, dto, default_passed, approver_passed)
            elif default_passed or approver_passed:
                await self._apply_experimenter_config_only(uow, target, dto, default_passed, approver_passed)

            await uow.users.save(target)
            await uow.commit()

        return entity_to_output(target)

    async def _apply_roles_update(
        self,
        uow: UnitOfWork,
        target: User,
        dto: UpdateUserRolesInput,
        default_passed: bool,
        approver_passed: bool,
    ) -> None:
        if not dto.roles or isinstance(dto.roles, UnsetType):
            msg = "User must have at least one role"
            raise InvalidUserDataError(msg)

        roles = set(dto.roles)
        target.set_roles(roles)

        if UserRole.EXPERIMENTER in roles:
            await self._sync_experimenter_config_after_roles(
                uow,
                target,
                dto,
                default_passed,
                approver_passed,
            )
        else:
            if default_passed or approver_passed:
                msg = "When experimenter role is not set, default_min_approves and approver_group must not be provided"
                raise InvalidUserDataError(msg)
            target.clear_experimenter_config()

    @staticmethod
    async def _sync_experimenter_config_after_roles(
        uow: UnitOfWork,
        target: User,
        dto: UpdateUserRolesInput,
        default_passed: bool,
        approver_passed: bool,
    ) -> None:
        has_config = bool(target.approver_group_ids) and (target.default_min_approves is not None)
        if not has_config and (not default_passed or not approver_passed):
            msg = (
                "When experimenter role is set and user has no existing "
                "approver config, default_min_approves and approver_group "
                "must be provided"
            )
            raise InvalidUserDataError(msg)
        if not has_config or default_passed or approver_passed:
            default_val = (
                dto.default_min_approves
                if default_passed and not isinstance(dto.default_min_approves, UnsetType)
                else None
            )

            approver_val = None
            if approver_passed and not isinstance(dto.approver_group_ids, UnsetType):
                approver_val = set(dto.approver_group_ids) if dto.approver_group_ids is not None else set()

            await UpdateUserRolesUsecase._apply_approver_group_update(uow, target, approver_val, default_val)

    @staticmethod
    async def _apply_experimenter_config_only(
        uow: UnitOfWork,
        target: User,
        dto: UpdateUserRolesInput,
        default_passed: bool,
        approver_passed: bool,
    ) -> None:
        if UserRole.EXPERIMENTER not in target.roles:
            msg = "Cannot set default_min_approves or approver_group for a user without experimenter role"
            raise InvalidUserDataError(msg)

        default_val = (
            dto.default_min_approves if default_passed and not isinstance(dto.default_min_approves, UnsetType) else None
        )

        approver_val = None
        if approver_passed and not isinstance(dto.approver_group_ids, UnsetType):
            approver_val = set(dto.approver_group_ids) if dto.approver_group_ids is not None else set()

        await UpdateUserRolesUsecase._apply_approver_group_update(uow, target, approver_val, default_val)

    @staticmethod
    async def _apply_approver_group_update(
        uow: UnitOfWork,
        target: User,
        approver_group_ids: set[UserId] | None,
        default_min_approves: int | None,
    ) -> None:
        if approver_group_ids is not None:
            await uow.users.validate_group(approver_group_ids)
        target.update_approver_group(
            approver_group_ids=approver_group_ids,
            default_min_approves=default_min_approves,
        )
