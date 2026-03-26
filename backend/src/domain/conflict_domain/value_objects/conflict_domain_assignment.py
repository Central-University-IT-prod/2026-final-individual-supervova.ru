from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId
    from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy


@dataclass(frozen=True)
class ConflictDomainAssignment:
    domain_id: ConflictDomainId
    policy: ConflictPolicy
