from datetime import timedelta
from typing import Protocol

from src.domain.user.value_objects.user_id import UserId


class TokenService(Protocol):
    def create_access_token(self, user_id: UserId, expires_delta: timedelta) -> str: ...

    def create_refresh_token(self, user_id: UserId, expires_delta: timedelta) -> str: ...

    def verify_access_token(self, token: str) -> UserId | None: ...

    def verify_refresh_token(self, token: str) -> UserId | None: ...
