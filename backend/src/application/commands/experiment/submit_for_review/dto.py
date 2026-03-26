from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class SubmitForReviewInput:
    experiment_id: UUID
