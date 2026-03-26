from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from typing import TYPE_CHECKING

from src.domain.common.base import BaseEntity

if TYPE_CHECKING:
    from src.domain.user.value_objects.refresh_token_id import RefreshTokenId
    from src.domain.user.value_objects.user_id import UserId


@dataclass
class RefreshToken(BaseEntity):
    id: RefreshTokenId | None
    user_id: UserId
    token_hash: str
    expires_at: datetime
    is_revoked: bool = False

    @classmethod
    def create(cls, user_id: UserId, token: str, expires_at: datetime) -> RefreshToken:
        token_hash = sha256(token.encode()).hexdigest()
        return cls(
            id=None,
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            is_revoked=False,
        )

    def revoke(self) -> None:
        self.is_revoked = True

    def is_valid(self) -> bool:
        return not self.is_revoked and datetime.now(UTC) < self.expires_at

    def verify_token(self, token: str) -> bool:
        token_hash = sha256(token.encode()).hexdigest()
        return token_hash == self.token_hash
