from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from src.application.ports.notification_sender import NotificationMessage
from src.domain.experiment.exceptions import ExperimentAlreadyExistsForFlagError, ExperimentNotFoundError
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.notification.value_objects import TRIGGER_SEVERITY_MAP, NotificationTrigger
from src.domain.user.value_objects.permission import Permission

if TYPE_CHECKING:
    from src.application.commands.experiment.start_experiment.dto import StartExperimentInput
    from src.application.interfaces.uow import UnitOfWork
    from src.application.ports.notification_dispatcher import NotificationDispatcher
    from src.domain.user.value_objects.user_id import UserId

logger = logging.getLogger(__name__)

_TRIGGER = NotificationTrigger.EXPERIMENT_STARTED


class StartExperimentUsecase:
    def __init__(self, uow: UnitOfWork, dispatcher: NotificationDispatcher) -> None:
        self._uow = uow
        self._dispatcher = dispatcher

    async def execute(self, initiator_id: UserId, dto: StartExperimentInput) -> None:
        experiment_id = ExperimentId(value=dto.experiment_id)
        experiment_name = ""
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_EXPERIMENTS)

            experiment = await uow.experiments.get_by_id(experiment_id)
            if experiment is None:
                msg = f"Experiment {dto.experiment_id} not found"
                raise ExperimentNotFoundError(msg)
            revision = await uow.experiment_revisions.get_current_revision_by_experiment_id(experiment_id)
            if revision is None:
                msg = f"Experiment {dto.experiment_id} not found"
                raise ExperimentNotFoundError(msg)

            existing_status = await uow.experiment_revisions.get_active_status_by_feature_flag_id(
                experiment.feature_flag_id,
                exclude_experiment_id=experiment_id,
            )
            if existing_status in (ExperimentStatus.RUNNING, ExperimentStatus.PAUSED):
                msg = "Another active experiment already exists for the same flag"
                raise ExperimentAlreadyExistsForFlagError(msg)

            experiment_name = revision.name
            revision.start()
            await uow.experiment_revisions.save(revision)
            await uow.commit()

        try:
            await self._dispatcher.notify(
                trigger=_TRIGGER,
                message=NotificationMessage(
                    trigger=_TRIGGER,
                    severity=TRIGGER_SEVERITY_MAP[_TRIGGER],
                    experiment_id=str(dto.experiment_id),
                    experiment_name=experiment_name,
                    metric_name="",
                    actual_value="",
                    threshold="",
                ),
                experiment_id=dto.experiment_id,
            )
        except Exception:
            logger.exception("Notification dispatch failed for %s", _TRIGGER)
