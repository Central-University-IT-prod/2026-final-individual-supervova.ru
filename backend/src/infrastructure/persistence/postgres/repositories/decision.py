from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.experiment.value_objects.experiment.revision_id import RevisionId
from src.infrastructure.persistence.postgres.mappers.decision import (
    decision_entity_to_model,
    decision_model_to_entity,
)
from src.infrastructure.persistence.postgres.models.decision import DecisionModel
from src.infrastructure.persistence.postgres.models.decision_flag_result import (
    DecisionFlagResultModel,
)
from src.infrastructure.persistence.postgres.models.experiment_revision import (
    ExperimentRevisionModel,
)
from src.infrastructure.persistence.postgres.models.variant import VariantModel

if TYPE_CHECKING:
    from datetime import datetime

    from sqlalchemy.ext.asyncio import AsyncSession

    from src.domain.decision.entities import Decision


class SqlAlchemyDecisionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, decision: Decision) -> None:
        model = decision_entity_to_model(decision)
        await self._session.merge(model)

    async def get_latest_by_subject(self, subject_id: str) -> Decision | None:
        result = await self._session.scalar(
            select(DecisionModel)
            .where(DecisionModel.subject_id == subject_id)
            .order_by(DecisionModel.created_at.desc())
            .limit(1)
            .options(
                selectinload(DecisionModel.flag_results).selectinload(
                    DecisionFlagResultModel.variant,
                ),
            ),
        )
        return decision_model_to_entity(result) if result else None

    async def count_active_participations(self, subject_id: str) -> int:
        stmt = (
            select(func.count(func.distinct(ExperimentRevisionModel.experiment_id)))
            .select_from(DecisionModel)
            .join(DecisionFlagResultModel, DecisionModel.id == DecisionFlagResultModel.decision_id)
            .join(VariantModel, DecisionFlagResultModel.variant_id == VariantModel.id)
            .join(ExperimentRevisionModel, VariantModel.revision_id == ExperimentRevisionModel.id)
            .where(
                DecisionModel.subject_id == subject_id,
                ExperimentRevisionModel.status == ExperimentStatus.RUNNING,
            )
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none() or 0

    async def count_recent_participations(self, subject_id: str, since: datetime) -> int:
        stmt = (
            select(func.count(func.distinct(DecisionFlagResultModel.experiment_id)))
            .select_from(DecisionModel)
            .join(DecisionFlagResultModel, DecisionModel.id == DecisionFlagResultModel.decision_id)
            .where(
                DecisionModel.subject_id == subject_id,
                DecisionModel.created_at >= since,
                DecisionFlagResultModel.experiment_id.is_not(None),
            )
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none() or 0

    async def get_active_assignments(self, subject_id: str) -> dict[ExperimentId, RevisionId]:
        stmt = (
            select(ExperimentRevisionModel.experiment_id, VariantModel.revision_id)
            .select_from(DecisionModel)
            .join(DecisionFlagResultModel, DecisionModel.id == DecisionFlagResultModel.decision_id)
            .join(VariantModel, DecisionFlagResultModel.variant_id == VariantModel.id)
            .join(ExperimentRevisionModel, VariantModel.revision_id == ExperimentRevisionModel.id)
            .where(
                DecisionModel.subject_id == subject_id,
                ExperimentRevisionModel.status == ExperimentStatus.RUNNING,
            )
        )
        result = await self._session.execute(stmt)
        rows = result.all()
        return {ExperimentId(exp_id): RevisionId(rev_id) for exp_id, rev_id in rows}
