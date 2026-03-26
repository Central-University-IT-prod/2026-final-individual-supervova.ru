from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from jose import ExpiredSignatureError, JWTError, jwt

from src.domain.user.value_objects.user_id import UserId


class JWTTokenService:
    def __init__(self, secret: str, algorithm: str) -> None:
        self._secret = secret
        self._algorithm = algorithm

    def _encode(self, payload: dict[str, Any]) -> str:
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def _decode(self, token: str) -> dict[str, Any]:
        return jwt.decode(token, self._secret, algorithms=[self._algorithm])

    def create_access_token(self, user_id: UserId, expires_delta: timedelta) -> str:
        now = datetime.now(tz=UTC)
        payload = {
            "sub": str(user_id.value),
            "type": "access",
            "iat": now.timestamp(),
            "exp": (now + expires_delta).timestamp(),
        }
        return self._encode(payload)

    def create_refresh_token(self, user_id: UserId, expires_delta: timedelta) -> str:
        now = datetime.now(tz=UTC)
        payload = {
            "sub": str(user_id.value),
            "type": "refresh",
            "iat": now.timestamp(),
            "exp": (now + expires_delta).timestamp(),
        }
        return self._encode(payload)

    def verify_access_token(self, token: str) -> UserId | None:
        try:
            payload = self._decode(token)
            if payload.get("type") != "access":
                return None
            return UserId(value=UUID(payload["sub"]))
        except (ExpiredSignatureError, JWTError, KeyError, ValueError):
            return None

    def verify_refresh_token(self, token: str) -> UserId | None:
        try:
            payload = self._decode(token)
            if payload.get("type") != "refresh":
                return None
            return UserId(value=UUID(payload["sub"]))
        except (ExpiredSignatureError, JWTError, KeyError, ValueError):
            return None
