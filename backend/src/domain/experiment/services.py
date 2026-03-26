from __future__ import annotations

from typing import TYPE_CHECKING

from src.domain.experiment.exceptions import InvalidExperimentDataError
from src.domain.experiment.value_objects import CompletionDecision, CompletionReason

if TYPE_CHECKING:
    from src.domain.experiment.entities.revision import ExperimentRevision


class ExperimentCompletionService:
    def validate_completion_decision(
        self,
        revision: ExperimentRevision,
        decision: CompletionDecision,
    ) -> None:
        if decision.reason == CompletionReason.ROLLOUT_WINNER and not decision.winner_variant:
            msg = "Winner variant is required for ROLLOUT_WINNER decision"
            raise InvalidExperimentDataError(msg)
        if decision.winner_variant:
            variant_names = {variant.name for variant in revision.variants}
            if decision.winner_variant.name not in variant_names:
                msg = f"Winner variant '{decision.winner_variant.name}' not found in experiment variants"
                raise InvalidExperimentDataError(msg)
