from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime
    from uuid import UUID

    from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy


@dataclass(frozen=True)
class GetConflictDomainOutput:
    conflict_domain_id: UUID
    name: str
    policy: ConflictPolicy
    description: str | None
    created_at: datetime
    updated_at: datetime
