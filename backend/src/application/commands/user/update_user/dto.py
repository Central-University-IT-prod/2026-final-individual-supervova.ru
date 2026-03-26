from dataclasses import dataclass
from datetime import datetime

from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId


@dataclass(frozen=True)
class UpdateUserInput:
    target_user_id: UserId
    full_name: str | None = None
    metadata: dict[str, str] | None = None
    username: str | None = None


@dataclass(frozen=True)
class UpdateUserOutput:
    user_id: UserId
    username: str
    email: str
    full_name: str
    roles: tuple[UserRole, ...]
    created_at: datetime
