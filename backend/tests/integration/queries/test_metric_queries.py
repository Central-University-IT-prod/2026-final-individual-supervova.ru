from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from uuid6 import uuid7

from src.domain.metric.exceptions import MetricNotFoundError
from src.domain.metric.value_objects import AggregationUnit, ComputationType
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.models.event import EventModel
from src.infrastructure.persistence.postgres.models.metric import MetricModel
from src.infrastructure.persistence.postgres.models.user import UserModel
from src.infrastructure.persistence.postgres.models.user_role import UserRoleModel
from src.infrastructure.persistence.postgres.queries.metric.get_metric import PostgresGetMetricQuery
from src.infrastructure.persistence.postgres.queries.metric.list_metrics import PostgresListMetricsQuery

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


class TestPostgresGetMetricQuery:
    async def test_get_by_key(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        event = EventModel(id=uuid7(), key="metric_evt_q", name="Metric Event")
        test_session.add(event)
        await test_session.flush()

        metric = MetricModel(
            id=uuid7(),
            key="conversion_rate_q",
            name="Conversion Rate",
            computation_type=ComputationType.RATE,
            aggregation_unit=AggregationUnit.EVENT,
            event_id=event.id,
        )
        test_session.add(metric)
        await test_session.flush()

        query = PostgresGetMetricQuery(uow)
        result = await query.execute(initiator_id=initiator, key="conversion_rate_q")

        assert result.key == "conversion_rate_q"
        assert result.computation_type == ComputationType.RATE

    async def test_get_by_key_not_found(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        query = PostgresGetMetricQuery(uow)

        with pytest.raises(MetricNotFoundError):
            await query.execute(initiator_id=initiator, key="nonexistent_metric")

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

        query = PostgresGetMetricQuery(uow)

        with pytest.raises(NotEnoughPermissionError):
            await query.execute(initiator_id=UserId(user_id), key="any")


class TestPostgresListMetricsQuery:
    async def test_list_metrics(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        event = EventModel(id=uuid7(), key="list_metric_evt_q", name="Event")
        test_session.add(event)
        await test_session.flush()

        for i in range(3):
            test_session.add(
                MetricModel(
                    id=uuid7(),
                    key=f"metric_list_{i}_q",
                    name=f"Metric {i}",
                    computation_type=ComputationType.AVG,
                    aggregation_unit=AggregationUnit.EVENT,
                    event_id=event.id,
                )
            )
        await test_session.flush()

        query = PostgresListMetricsQuery(uow)
        result = await query.execute(initiator_id=initiator, limit=10, offset=0)

        assert result.total >= 3

    async def test_list_metrics_pagination(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        event = EventModel(id=uuid7(), key="page_metric_evt_q", name="Event")
        test_session.add(event)
        await test_session.flush()

        for i in range(5):
            test_session.add(
                MetricModel(
                    id=uuid7(),
                    key=f"metric_page_{i}_q",
                    name=f"Metric {i}",
                    computation_type=ComputationType.AVG,
                    aggregation_unit=AggregationUnit.EVENT,
                    event_id=event.id,
                )
            )
        await test_session.flush()

        query = PostgresListMetricsQuery(uow)
        result = await query.execute(initiator_id=initiator, limit=2, offset=0)

        assert len(result.items) == 2
        assert result.total >= 5
