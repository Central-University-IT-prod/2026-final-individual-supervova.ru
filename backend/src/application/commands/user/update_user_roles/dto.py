from dataclasses import dataclass

from src.domain.common.value_objects.unset import UNSET, UnsetType
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId


@dataclass(frozen=True)
class UpdateUserRolesInput:
    target_user_id: UserId
    roles: set[UserRole] | UnsetType = UNSET
    default_min_approves: int | None | UnsetType = UNSET
    approver_group_ids: set[UserId] | None | UnsetType = UNSET


@dataclass(frozen=True)
class UpdateUserRolesOutput:
    user_id: UserId
    roles: tuple[UserRole, ...]
    default_min_approves: int | None
    approver_group_ids: tuple[UserId, ...]
