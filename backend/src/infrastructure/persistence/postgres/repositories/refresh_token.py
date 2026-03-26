from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from src.infrastructure.persistence.postgres.mappers.refresh_token import (
    refresh_token_entity_to_model,
    refresh_token_model_to_entity,
)
from src.infrastructure.persistence.postgres.models.refresh_token import (
    RefreshTokenModel,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from src.domain.user.entities.refresh_token import RefreshToken


class SqlAlchemyRefreshTokenRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, token: RefreshToken) -> RefreshToken:
        model = refresh_token_entity_to_model(token)
        merged = await self._session.merge(model)
        return refresh_token_model_to_entity(merged)

    async def get_by_token_hash(self, token_hash: str) -> RefreshToken | None:
        result = await self._session.scalar(
            select(RefreshTokenModel).where(
                RefreshTokenModel.token_hash == token_hash,
            ),
        )
        return refresh_token_model_to_entity(result) if result else None
