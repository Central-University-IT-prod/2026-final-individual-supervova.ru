from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.domain.feature_flag.entities import FeatureFlag
    from src.domain.feature_flag.value_objects import FeatureFlagId


class FeatureFlagRepository(Protocol):
    async def save(self, flag: FeatureFlag) -> FeatureFlag: ...

    async def get_by_key(self, key: str) -> FeatureFlag | None: ...

    async def get_by_id(self, flag_id: FeatureFlagId) -> FeatureFlag | None: ...

    async def get_by_keys(self, keys: list[str]) -> dict[str, FeatureFlag]: ...

    async def get_key_by_id(self, flag_id: FeatureFlagId) -> str | None: ...
