from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.domain.user.entities import RefreshToken


class RefreshTokenRepository(Protocol):
    async def save(self, token: RefreshToken) -> RefreshToken: ...

    async def get_by_token_hash(self, token_hash: str) -> RefreshToken | None: ...
