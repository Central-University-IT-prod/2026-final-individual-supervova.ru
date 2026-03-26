from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Set as AbstractSet
    from uuid import UUID

    from src.application.queries.experiment.get_experiment.dto import GetExperimentOutput
    from src.application.queries.experiment.include import ExperimentInclude


class GetExperimentQueryHandlerInterface(Protocol):
    async def execute(
        self,
        experiment_id: UUID,
        include: AbstractSet[ExperimentInclude] | None = None,
    ) -> GetExperimentOutput | None: ...
