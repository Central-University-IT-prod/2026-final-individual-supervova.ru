from dataclasses import dataclass
from datetime import datetime

from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId


@dataclass(frozen=True)
class UserApproverOutput:
    user_id: UserId
    username: str
    email: str
    full_name: str


@dataclass(frozen=True)
class GetCurrentUserOutput:
    user_id: UserId
    username: str
    email: str
    full_name: str
    roles: tuple[UserRole, ...]
    is_active: bool
    default_min_approves: int | None
    approver_group_ids: tuple[UserId, ...]
    created_at: datetime
    updated_at: datetime

    approver_group: list[UserApproverOutput] | None = None
