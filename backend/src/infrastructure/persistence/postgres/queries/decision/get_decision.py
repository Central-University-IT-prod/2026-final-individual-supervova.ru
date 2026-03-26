from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.application.queries.decision.get_decision.dto import (
    FlagDecisionResultOutput,
    GetDecisionOutput,
)
from src.infrastructure.persistence.postgres.models.decision import DecisionModel
from src.infrastructure.persistence.postgres.models.decision_flag_result import (
    DecisionFlagResultModel,
)
from src.infrastructure.persistence.postgres.models.feature_flag import FeatureFlagModel

if TYPE_CHECKING:
    from uuid import UUID

    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresGetDecisionQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, decision_id: UUID) -> GetDecisionOutput | None:
        async with self._uow as uow:
            stmt = (
                select(DecisionModel)
                .where(DecisionModel.id == decision_id)
                .options(
                    selectinload(DecisionModel.flag_results).selectinload(
                        DecisionFlagResultModel.variant,
                    ),
                )
            )

            result = await uow.session.scalars(stmt)
            model = result.first()

            if model is None:
                return None

            flag_dtos: list[FlagDecisionResultOutput] = []
            for flag_result in model.flag_results:
                flag_stmt = select(FeatureFlagModel.key).where(
                    FeatureFlagModel.id == flag_result.feature_flag_id,
                )
                flag_key_result = await uow.session.scalar(flag_stmt)
                flag_key = flag_key_result or ""

                flag_dtos.append(
                    FlagDecisionResultOutput(
                        flag_key=flag_key,
                        value=flag_result.value,
                        experiment_id=flag_result.experiment_id,
                        variant_name=flag_result.variant.name if flag_result.variant else None,
                        is_experiment_applied=flag_result.experiment_id is not None,
                    ),
                )

        return GetDecisionOutput(
            decision_id=model.id,
            subject_id=model.subject_id,
            subject_attributes=model.subject_attributes,
            flags=flag_dtos,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
