from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class PauseExperimentInput:
    experiment_id: UUID
