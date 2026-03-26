from dataclasses import dataclass
from datetime import datetime

from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId


@dataclass(frozen=True)
class AuthenticateInput:
    username: str
    password: str


@dataclass(frozen=True)
class AuthenticateOutput:
    access_token: str
    refresh_token: str
    user_id: UserId
    username: str
    email: str
    full_name: str
    roles: tuple[UserRole, ...]
    approver_group_ids: tuple[UserId, ...]
    default_min_approves: int | None
    created_at: datetime
