from __future__ import annotations

from typing import TYPE_CHECKING

from src.domain.experiment.exceptions import ExperimentNotFoundError
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.user.value_objects.permission import Permission

if TYPE_CHECKING:
    from src.application.commands.experiment.reopen_experiment.dto import ReopenExperimentInput
    from src.application.interfaces.uow import UnitOfWork
    from src.domain.user.value_objects.user_id import UserId


class ReopenExperimentUsecase:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(self, initiator_id: UserId, dto: ReopenExperimentInput) -> None:
        experiment_id = ExperimentId(value=dto.experiment_id)
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_EXPERIMENTS)
            revision = await uow.experiment_revisions.get_current_revision_by_experiment_id(experiment_id)
            if revision is None:
                msg = f"Experiment {dto.experiment_id} not found"
                raise ExperimentNotFoundError(msg)
            revision.reopen()
            await uow.experiment_revisions.save(revision)
            await uow.commit()
