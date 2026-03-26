from __future__ import annotations

from uuid6 import uuid7

from src.domain.experiment.entities.review import ExperimentReview
from src.domain.experiment.value_objects import ReviewAction, ReviewId, RevisionId
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.models.experiment_review import (
    ExperimentReviewModel,
)


def experiment_review_model_to_entity(model: ExperimentReviewModel) -> ExperimentReview:
    return ExperimentReview(
        id=ReviewId(value=model.id),
        experiment_revision_id=RevisionId(value=model.experiment_revision_id),
        action=ReviewAction(model.action),
        approver_id=UserId(value=model.approver_id),
        comment=model.comment,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def experiment_review_entity_to_model(entity: ExperimentReview) -> ExperimentReviewModel:
    return ExperimentReviewModel(
        id=entity.id.value if entity.id else uuid7(),
        experiment_revision_id=entity.experiment_revision_id.value,
        action=entity.action,
        approver_id=entity.approver_id.value,
        comment=entity.comment,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
