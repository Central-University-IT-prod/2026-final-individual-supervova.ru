from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from src.domain.conflict_domain.value_objects.conflict_policy import (
    ConflictPolicy,
)


@dataclass(frozen=True)
class CreateConflictDomainInput:
    name: str
    policy: ConflictPolicy
    description: str | None = None


@dataclass(frozen=True)
class CreateConflictDomainOutput:
    conflict_domain_id: UUID
    name: str
    policy: ConflictPolicy
    description: str | None
    created_at: datetime
    updated_at: datetime
