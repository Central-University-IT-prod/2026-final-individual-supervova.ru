from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from uuid import UUID

    from src.application.queries.conflict_domain.get_conflict_domain.dto import (
        GetConflictDomainOutput,
    )
    from src.domain.user.value_objects.user_id import UserId


class GetConflictDomainQueryHandlerInterface(Protocol):
    async def execute(self, initiator_id: UserId, conflict_domain_id: UUID) -> GetConflictDomainOutput | None: ...
