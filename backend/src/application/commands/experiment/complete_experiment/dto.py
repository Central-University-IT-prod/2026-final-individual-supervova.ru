from dataclasses import dataclass
from uuid import UUID

from src.domain.experiment.value_objects.experiment.completion_reason import CompletionReason


@dataclass(frozen=True)
class CompleteExperimentInput:
    experiment_id: UUID
    reason: CompletionReason
    comment: str
    winner_variant_name: str | None = None
