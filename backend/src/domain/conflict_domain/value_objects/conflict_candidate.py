from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from decimal import Decimal

    from src.domain.conflict_domain.value_objects.conflict_domain_assignment import ConflictDomainAssignment
    from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
    from src.domain.experiment.value_objects.experiment.revision_id import RevisionId


@dataclass(frozen=True)
class ConflictCandidate:
    experiment_id: ExperimentId
    revision_id: RevisionId
    priority: int
    bid: Decimal | None = None
    domain_assignments: tuple[ConflictDomainAssignment, ...] = ()
