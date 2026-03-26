from dataclasses import dataclass
from uuid import UUID

from src.domain.experiment.value_objects.review.review_action import ReviewAction


@dataclass(frozen=True)
class ReviewExperimentInput:
    experiment_id: UUID
    action: ReviewAction
    comment: str | None = None
