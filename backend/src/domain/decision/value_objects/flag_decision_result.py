from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from src.domain.decision.value_objects.decision_status import DecisionStatus

if TYPE_CHECKING:
    from src.domain.experiment.value_objects import ExperimentId, Variant
    from src.domain.feature_flag.value_objects import FeatureFlagId


@dataclass(frozen=True)
class FlagDecisionResult:
    feature_flag_id: FeatureFlagId
    value: Any
    experiment_id: ExperimentId | None = None
    variant: Variant | None = None
    status: DecisionStatus = DecisionStatus.APPLIED

    @property
    def is_experiment_applied(self) -> bool:
        return self.experiment_id is not None and self.variant is not None
