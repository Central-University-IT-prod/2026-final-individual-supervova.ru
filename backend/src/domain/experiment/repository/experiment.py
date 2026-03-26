from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.domain.experiment.entities import Experiment
    from src.domain.experiment.value_objects import ExperimentId


class ExperimentRepository(Protocol):
    async def save(self, experiment: Experiment) -> None: ...

    async def get_by_id(self, experiment_id: ExperimentId) -> Experiment | None: ...
