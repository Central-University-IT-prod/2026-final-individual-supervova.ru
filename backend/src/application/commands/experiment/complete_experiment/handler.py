from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from src.application.ports.notification_sender import NotificationMessage
from src.domain.experiment.exceptions import ExperimentNotFoundError
from src.domain.experiment.value_objects.experiment.completion_decision import CompletionDecision
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.notification.value_objects import TRIGGER_SEVERITY_MAP, NotificationTrigger
from src.domain.user.value_objects.permission import Permission

if TYPE_CHECKING:
    from src.application.commands.experiment.complete_experiment.dto import CompleteExperimentInput
    from src.application.interfaces.uow import UnitOfWork
    from src.application.ports.notification_dispatcher import NotificationDispatcher
    from src.domain.experiment.value_objects.experiment.variant import Variant
    from src.domain.user.value_objects.user_id import UserId

logger = logging.getLogger(__name__)

_TRIGGER = NotificationTrigger.EXPERIMENT_COMPLETED


class CompleteExperimentUsecase:
    def __init__(self, uow: UnitOfWork, dispatcher: NotificationDispatcher) -> None:
        self._uow = uow
        self._dispatcher = dispatcher

    async def execute(self, initiator_id: UserId, dto: CompleteExperimentInput) -> None:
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

            winner_variant: Variant | None = None
            if dto.winner_variant_name:
                winner_variant = next((v for v in revision.variants if v.name == dto.winner_variant_name), None)

            decision = CompletionDecision(
                reason=dto.reason,
                comment=dto.comment,
                winner_variant=winner_variant,
            )
            revision.validate_completion_decision(decision)
            revision.mark_completed()
            experiment.set_completion_decision(decision)
            experiment_name = revision.name

            await uow.experiment_revisions.save(revision)
            await uow.experiments.save(experiment)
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
                    extra={"reason": dto.reason.value if dto.reason else ""},
                ),
                experiment_id=dto.experiment_id,
            )
        except Exception:
            logger.exception("Notification dispatch failed for %s", _TRIGGER)
