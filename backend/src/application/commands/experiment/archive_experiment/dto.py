from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class ArchiveExperimentInput:
    experiment_id: UUID
