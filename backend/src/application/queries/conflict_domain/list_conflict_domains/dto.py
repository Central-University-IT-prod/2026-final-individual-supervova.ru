from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy


@dataclass(frozen=True)
class ListConflictDomainsItem:
    conflict_domain_id: str
    name: str
    policy: ConflictPolicy
    description: str | None


@dataclass(frozen=True)
class ListConflictDomainsOutput:
    items: list[ListConflictDomainsItem]
    total: int
