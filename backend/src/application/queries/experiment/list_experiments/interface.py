from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Set as AbstractSet

    from src.application.queries.experiment.include import ExperimentInclude
    from src.application.queries.experiment.list_experiments.dto import ListExperimentsOutput
    from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
    from src.domain.user.value_objects.user_id import UserId


class ListExperimentsQueryHandlerInterface(Protocol):
    async def execute(
        self,
        initiator_id: UserId,
        limit: int,
        offset: int,
        status: ExperimentStatus | None = None,
        include: AbstractSet[ExperimentInclude] | None = None,
    ) -> ListExperimentsOutput: ...
