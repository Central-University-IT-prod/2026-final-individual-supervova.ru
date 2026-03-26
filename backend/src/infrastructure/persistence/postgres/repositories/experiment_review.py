from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select

from src.domain.experiment.value_objects.review.review_action import ReviewAction
from src.infrastructure.persistence.postgres.mappers.experiment_review import (
    experiment_review_entity_to_model,
    experiment_review_model_to_entity,
)
from src.infrastructure.persistence.postgres.models.experiment_review import (
    ExperimentReviewModel,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession

    from src.domain.experiment.entities.review import ExperimentReview
    from src.domain.experiment.value_objects import RevisionId


class SqlAlchemyExperimentReviewRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, review: ExperimentReview) -> None:
        model = experiment_review_entity_to_model(review)
        await self._session.merge(model)

    async def count_approvals_for_revision(self, revision_id: RevisionId) -> int:
        result = await self._session.scalar(
            select(func.count())
            .select_from(ExperimentReviewModel)
            .where(
                ExperimentReviewModel.experiment_revision_id == revision_id.value,
                ExperimentReviewModel.action == ReviewAction.APPROVED,
            ),
        )
        return result or 0

    async def get_by_revision_id(
        self,
        revision_id: RevisionId,
    ) -> Sequence[ExperimentReview]:
        result = await self._session.scalars(
            select(ExperimentReviewModel).where(
                ExperimentReviewModel.experiment_revision_id == revision_id.value,
            ),
        )
        return [experiment_review_model_to_entity(m) for m in result.all()]
