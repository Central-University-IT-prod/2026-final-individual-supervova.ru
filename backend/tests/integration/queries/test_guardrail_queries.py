from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from uuid6 import uuid7

from src.domain.guardrail.exceptions import GuardrailNotFoundError
from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.metric.value_objects import AggregationUnit, ComputationType
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.models.event import EventModel
from src.infrastructure.persistence.postgres.models.guardrail import GuardrailModel
from src.infrastructure.persistence.postgres.models.metric import MetricModel
from src.infrastructure.persistence.postgres.models.user import UserModel
from src.infrastructure.persistence.postgres.models.user_role import UserRoleModel
from src.infrastructure.persistence.postgres.queries.guardrail.get_guardrail import PostgresGetGuardrailQuery
from src.infrastructure.persistence.postgres.queries.guardrail.list_guardrails import PostgresListGuardrailsQuery

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.asyncio


async def _create_viewer(session: AsyncSession) -> UserId:
    user_id = uuid7()
    session.add(
        UserModel(
            id=user_id, username=f"viewer_{user_id}", email=f"v_{user_id}@t.com", full_name="V", password_hash="h"
        )
    )
    session.add(UserRoleModel(id=uuid7(), user_id=user_id, role="viewer"))
    await session.flush()
    return UserId(user_id)


async def _create_metric(session: AsyncSession) -> MetricModel:
    event = EventModel(id=uuid7(), key=f"guardrail_evt_{uuid7()}", name="Event")
    session.add(event)
    await session.flush()
    metric = MetricModel(
        id=uuid7(),
        key=f"guardrail_metric_{uuid7()}",
        name="Metric",
        computation_type=ComputationType.AVG,
        aggregation_unit=AggregationUnit.EVENT,
        event_id=event.id,
    )
    session.add(metric)
    await session.flush()
    return metric


class TestPostgresGetGuardrailQuery:
    async def test_get_by_id(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        metric = await _create_metric(test_session)
        guardrail_id = uuid7()
        model = GuardrailModel(
            id=guardrail_id,
            metric_id=metric.id,
            threshold=5,
            observation_window_seconds=3600,
            action=GuardrailAction.PAUSE,
        )
        test_session.add(model)
        await test_session.flush()

        query = PostgresGetGuardrailQuery(uow)
        result = await query.execute(initiator_id=initiator, guardrail_id=guardrail_id)

        assert result.id == guardrail_id
        assert result.action == GuardrailAction.PAUSE

    async def test_get_by_id_not_found(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        query = PostgresGetGuardrailQuery(uow)

        with pytest.raises(GuardrailNotFoundError):
            await query.execute(initiator_id=initiator, guardrail_id=uuid7())

    async def test_permission_denied(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        user_id = uuid7()
        test_session.add(
            UserModel(
                id=user_id,
                username=f"no_role_{user_id}",
                email=f"nr_{user_id}@t.com",
                full_name="NR",
                password_hash="h",
            )
        )
        await test_session.flush()

        query = PostgresGetGuardrailQuery(uow)

        with pytest.raises(NotEnoughPermissionError):
            await query.execute(initiator_id=UserId(user_id), guardrail_id=uuid7())


class TestPostgresListGuardrailsQuery:
    async def test_list(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        metric = await _create_metric(test_session)
        for _ in range(3):
            test_session.add(
                GuardrailModel(
                    id=uuid7(),
                    metric_id=metric.id,
                    threshold=10,
                    observation_window_seconds=7200,
                    action=GuardrailAction.PAUSE,
                )
            )
        await test_session.flush()

        query = PostgresListGuardrailsQuery(uow)
        result = await query.execute(initiator_id=initiator, limit=10, offset=0)

        assert result.total >= 3

    async def test_list_filter_by_metric_id(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        metric_a = await _create_metric(test_session)
        metric_b = await _create_metric(test_session)
        test_session.add(
            GuardrailModel(
                id=uuid7(),
                metric_id=metric_a.id,
                threshold=1,
                observation_window_seconds=100,
                action=GuardrailAction.PAUSE,
            )
        )
        test_session.add(
            GuardrailModel(
                id=uuid7(),
                metric_id=metric_b.id,
                threshold=2,
                observation_window_seconds=200,
                action=GuardrailAction.PAUSE,
            )
        )
        await test_session.flush()

        query = PostgresListGuardrailsQuery(uow)
        result = await query.execute(initiator_id=initiator, limit=10, offset=0, metric_id=metric_a.id)

        assert all(item.metric_id == metric_a.id for item in result.items)
