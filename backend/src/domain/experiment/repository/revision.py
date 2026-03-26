from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from decimal import Decimal

    from src.domain.conflict_domain.value_objects.conflict_domain_assignment import ConflictDomainAssignment
    from src.domain.experiment.entities.revision import ExperimentRevision
    from src.domain.experiment.value_objects import ExperimentId
    from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
    from src.domain.experiment.value_objects.experiment.revision_id import RevisionId
    from src.domain.experiment.value_objects.experiment.variant import Variant
    from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
    from src.domain.targeting.value_objects.targeting_rule import TargetingRule


@dataclass
class ActiveRevisionData:
    flag_key: str
    experiment_id: ExperimentId
    revision_id: RevisionId
    audience_share: Decimal
    variants: list[Variant]
    targeting_rule: TargetingRule | None
    priority: int
    bid: Decimal | None = None
    conflict_domains: list[ConflictDomainAssignment] = field(default_factory=list)
    is_rolling_back: bool = False


class RevisionRepository(Protocol):
    async def save(self, revision: ExperimentRevision) -> None: ...

    async def get_current_revision_by_experiment_id(
        self,
        experiment_id: ExperimentId,
    ) -> ExperimentRevision | None: ...

    async def get_current_status_by_feature_flag_id(
        self, feature_flag_id: FeatureFlagId
    ) -> ExperimentStatus | None: ...

    async def get_active_status_by_feature_flag_id(
        self,
        feature_flag_id: FeatureFlagId,
        exclude_experiment_id: ExperimentId | None = None,
    ) -> ExperimentStatus | None: ...

    async def get_active_by_flag_keys(
        self,
        flag_keys: list[str],
    ) -> list[ActiveRevisionData]: ...
