from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from src.infrastructure.persistence.postgres.mappers.feature_flag import (
    feature_flag_entity_to_model,
    feature_flag_model_to_entity,
)
from src.infrastructure.persistence.postgres.models.feature_flag import FeatureFlagModel

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from src.domain.feature_flag.entities import FeatureFlag
    from src.domain.feature_flag.value_objects import FeatureFlagId


class SqlAlchemyFeatureFlagRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, flag: FeatureFlag) -> FeatureFlag:
        model = feature_flag_entity_to_model(flag)
        merged = await self._session.merge(model)
        return feature_flag_model_to_entity(merged)

    async def get_by_key(self, key: str) -> FeatureFlag | None:
        result = await self._session.scalar(
            select(FeatureFlagModel).where(FeatureFlagModel.key == key),
        )
        return feature_flag_model_to_entity(result) if result else None

    async def get_by_id(self, flag_id: FeatureFlagId) -> FeatureFlag | None:
        result = await self._session.scalar(
            select(FeatureFlagModel).where(FeatureFlagModel.id == flag_id.value),
        )
        return feature_flag_model_to_entity(result) if result else None

    async def get_by_keys(self, keys: list[str]) -> dict[str, FeatureFlag]:
        if not keys:
            return {}
        result = await self._session.scalars(
            select(FeatureFlagModel).where(FeatureFlagModel.key.in_(keys)),
        )
        return {m.key: feature_flag_model_to_entity(m) for m in result.all()}

    async def get_key_by_id(self, flag_id: FeatureFlagId) -> str | None:
        return await self._session.scalar(
            select(FeatureFlagModel.key).where(FeatureFlagModel.id == flag_id.value),
        )
