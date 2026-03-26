from dataclasses import dataclass

from src.domain.user.value_objects.user_id import UserId


@dataclass(frozen=True)
class UserOutput:
    user_id: UserId
    username: str
    email: str
    full_name: str
