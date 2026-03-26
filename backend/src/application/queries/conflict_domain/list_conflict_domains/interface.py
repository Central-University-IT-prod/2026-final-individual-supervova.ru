from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.application.queries.conflict_domain.list_conflict_domains.dto import (
        ListConflictDomainsOutput,
    )
    from src.domain.user.value_objects.user_id import UserId


class ListConflictDomainsQueryHandlerInterface(Protocol):
    async def execute(self, initiator_id: UserId, limit: int, offset: int) -> ListConflictDomainsOutput: ...
