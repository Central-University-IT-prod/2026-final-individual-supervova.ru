from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from uuid6 import uuid7

from src.infrastructure.persistence.postgres.models.decision import DecisionModel
from src.infrastructure.persistence.postgres.models.decision_flag_result import DecisionFlagResultModel
from src.infrastructure.persistence.postgres.models.feature_flag import FeatureFlagModel
from src.infrastructure.persistence.postgres.queries.decision.get_decision import PostgresGetDecisionQuery

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.asyncio


class TestPostgresGetDecisionQuery:
    async def test_get_by_id(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        flag = FeatureFlagModel(
            id=uuid7(),
            key="decision_flag_q",
            value_type="BOOLEAN",
            default_value=False,
            description=None,
        )
        test_session.add(flag)
        await test_session.flush()

        decision_id = uuid7()
        decision = DecisionModel(
            id=decision_id,
            subject_id="user_123",
            subject_attributes={"country": "US"},
        )
        test_session.add(decision)
        await test_session.flush()

        flag_result = DecisionFlagResultModel(
            id=uuid7(),
            decision_id=decision_id,
            feature_flag_id=flag.id,
            value=True,
            experiment_id=None,
            variant_id=None,
        )
        test_session.add(flag_result)
        await test_session.flush()

        query = PostgresGetDecisionQuery(uow)
        result = await query.execute(decision_id=decision_id)

        assert result is not None
        assert result.decision_id == decision_id
        assert result.subject_id == "user_123"
        assert len(result.flags) == 1
        assert result.flags[0].flag_key == "decision_flag_q"
        assert result.flags[0].is_experiment_applied is False

    async def test_get_by_id_not_found(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        query = PostgresGetDecisionQuery(uow)
        result = await query.execute(decision_id=uuid7())

        assert result is None
