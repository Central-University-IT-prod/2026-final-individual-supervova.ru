from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from uuid import UUID

    from src.application.queries.feature_flag.get_feature_flag.dto import (
        GetFeatureFlagOutput,
    )
    from src.application.queries.feature_flag.include import FeatureFlagInclude
    from src.domain.user.value_objects.user_id import UserId


class GetFeatureFlagQueryHandlerInterface(Protocol):
    async def execute(
        self,
        initiator_id: UserId,
        flag_id: UUID,
        include: set[FeatureFlagInclude] | None = None,
    ) -> GetFeatureFlagOutput: ...
