from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Sequence

    from src.domain.conflict_domain.entities import ConflictDomain
    from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId


class ConflictDomainRepository(Protocol):
    async def save(self, domain: ConflictDomain) -> None: ...

    async def ensure_exists(self, ids: Sequence[ConflictDomainId]) -> None: ...
