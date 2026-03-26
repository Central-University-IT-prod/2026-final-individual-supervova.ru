from dataclasses import dataclass
from datetime import datetime

from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId


@dataclass(frozen=True)
class CreateUserInput:
    username: str
    email: str
    password: str
    full_name: str
    roles: set[UserRole]
    approver_group_ids: set[UserId] | None = None
    default_min_approves: int | None = None


@dataclass(frozen=True)
class CreateUserOutput:
    user_id: UserId
    username: str
    email: str
    full_name: str
    roles: tuple[UserRole, ...]
    created_at: datetime
