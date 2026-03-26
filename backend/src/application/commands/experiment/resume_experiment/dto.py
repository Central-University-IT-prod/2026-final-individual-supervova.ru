from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class ResumeExperimentInput:
    experiment_id: UUID
