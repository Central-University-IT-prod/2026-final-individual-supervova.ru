from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class ReopenExperimentInput:
    experiment_id: UUID
