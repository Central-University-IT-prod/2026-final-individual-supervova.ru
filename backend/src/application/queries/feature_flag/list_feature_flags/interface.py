from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.application.queries.feature_flag.include import FeatureFlagInclude
    from src.application.queries.feature_flag.list_feature_flags.dto import (
        ListFeatureFlagsOutput,
    )
    from src.domain.user.value_objects.user_id import UserId


class ListFeatureFlagsQueryHandlerInterface(Protocol):
    async def execute(
        self,
        initiator_id: UserId,
        limit: int,
        offset: int,
        include: set[FeatureFlagInclude] | None = None,
    ) -> ListFeatureFlagsOutput: ...
