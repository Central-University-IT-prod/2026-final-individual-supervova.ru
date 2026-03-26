from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from uuid6 import uuid7

from src.application.commands.experiment.review_experiment.mapper import input_to_review
from src.application.ports.notification_sender import NotificationMessage
from src.domain.experiment.exceptions import ExperimentNotFoundError
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.experiment.value_objects.review.review_action import ReviewAction
from src.domain.experiment.value_objects.review.review_id import ReviewId
from src.domain.notification.value_objects import TRIGGER_SEVERITY_MAP, NotificationTrigger
from src.domain.user.value_objects.permission import Permission

if TYPE_CHECKING:
    from src.application.commands.experiment.review_experiment.dto import ReviewExperimentInput
    from src.application.interfaces.uow import UnitOfWork
    from src.application.ports.notification_dispatcher import NotificationDispatcher
    from src.domain.user.value_objects.user_id import UserId

logger = logging.getLogger(__name__)

_ACTION_TO_TRIGGER: dict[ReviewAction, NotificationTrigger | None] = {
    ReviewAction.APPROVED: NotificationTrigger.EXPERIMENT_APPROVED,
    ReviewAction.REJECTED: NotificationTrigger.EXPERIMENT_REJECTED,
    ReviewAction.REQUEST_CHANGES: None,
}


class ReviewExperimentUsecase:
    def __init__(self, uow: UnitOfWork, dispatcher: NotificationDispatcher) -> None:
        self._uow = uow
        self._dispatcher = dispatcher

    async def execute(self, initiator_id: UserId, dto: ReviewExperimentInput) -> None:
        experiment_id = ExperimentId(value=dto.experiment_id)
        experiment_name = ""
        notify_trigger: NotificationTrigger | None = None

        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.REVIEW_EXPERIMENTS)

            experiment = await uow.experiments.get_by_id(experiment_id)
            if experiment is None:
                msg = f"Experiment {dto.experiment_id} not found"
                raise ExperimentNotFoundError(msg)

            revision = await uow.experiment_revisions.get_current_revision_by_experiment_id(experiment_id)
            if revision is None:
                msg = f"Experiment {dto.experiment_id} not found"
                raise ExperimentNotFoundError(msg)

            experiment_name = revision.name
            min_approvals = await uow.users.ensure_approver(
                initiator_id=initiator_id,
                owner_id=experiment.owner_id,
            )

            review = input_to_review(
                dto=dto,
                revision_id=revision.id,  # type: ignore[arg-type]
                approver_id=initiator_id,
                review_id=ReviewId(uuid7()),
            )
            await uow.experiment_reviews.save(review)
            await uow.flush()

            if dto.action == ReviewAction.APPROVED:
                approval_count = await uow.experiment_reviews.count_approvals_for_revision(
                    revision.id  # type: ignore[arg-type]
                )
                if approval_count >= min_approvals:
                    revision.approve()
                    await uow.experiment_revisions.save(revision)
                    notify_trigger = NotificationTrigger.EXPERIMENT_APPROVED
            elif dto.action == ReviewAction.REQUEST_CHANGES:
                revision.request_changes()
                await uow.experiment_revisions.save(revision)
            elif dto.action == ReviewAction.REJECTED:
                revision.reject()
                await uow.experiment_revisions.save(revision)
                notify_trigger = NotificationTrigger.EXPERIMENT_REJECTED

            await uow.commit()

        if notify_trigger is not None:
            try:
                await self._dispatcher.notify(
                    trigger=notify_trigger,
                    message=NotificationMessage(
                        trigger=notify_trigger,
                        severity=TRIGGER_SEVERITY_MAP[notify_trigger],
                        experiment_id=str(dto.experiment_id),
                        experiment_name=experiment_name,
                        metric_name="",
                        actual_value="",
                        threshold="",
                    ),
                    experiment_id=dto.experiment_id,
                )
            except Exception:
                logger.exception("Notification dispatch failed for %s", notify_trigger)
