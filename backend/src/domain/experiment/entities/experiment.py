from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import TYPE_CHECKING

from src.domain.common.base import BaseEntity
from src.domain.experiment.exceptions import InvalidExperimentDataError

if TYPE_CHECKING:
    from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId
    from src.domain.experiment.value_objects import CompletionDecision, ExperimentId
    from src.domain.feature_flag.value_objects import FeatureFlagId
    from src.domain.user.value_objects.user_id import UserId


@dataclass
class Experiment(BaseEntity):
    id: ExperimentId | None
    feature_flag_id: FeatureFlagId
    owner_id: UserId
    completion_decision: CompletionDecision | None = None
    priority: int = 0
    bid: Decimal | None = None
    conflict_domain_ids: list[ConflictDomainId] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.priority < 0:
            msg = "Experiment priority must be non-negative"
            raise InvalidExperimentDataError(msg)
        if self.bid is not None and self.bid < Decimal(0):
            msg = "Experiment bid must be non-negative"
            raise InvalidExperimentDataError(msg)

    def set_completion_decision(self, decision: CompletionDecision) -> None:
        self.completion_decision = decision
