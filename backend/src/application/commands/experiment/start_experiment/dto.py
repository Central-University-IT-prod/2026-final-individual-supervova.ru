from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class StartExperimentInput:
    experiment_id: UUID
