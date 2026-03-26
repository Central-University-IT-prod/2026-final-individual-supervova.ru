from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Set as AbstractSet

    from src.application.queries.user.get_current_user.dto import GetCurrentUserOutput
    from src.application.queries.user.include import UserInclude
    from src.domain.user.value_objects.user_id import UserId


class GetCurrentUserQueryHandlerInterface(Protocol):
    async def execute(
        self,
        initiator_id: UserId,
        include: AbstractSet[UserInclude] | None = None,
    ) -> GetCurrentUserOutput: ...
