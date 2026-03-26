from datetime import timedelta
from decimal import Decimal

import pytest
from dirty_equals import IsUUID
from sqlalchemy.ext.asyncio import AsyncSession
from uuid6 import uuid7

from src.domain.event.entities import Event
from src.domain.event.value_objects.event_type_id import EventTypeId
from src.domain.guardrail.entities.guardrail import Guardrail
from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
from src.domain.guardrail.value_objects.observation_window import ObservationWindow
from src.domain.metric.entities import Metric
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType
from src.domain.metric.value_objects.event_computation_settings import EventComputationSettings
from src.domain.metric.value_objects.metric_id import MetricId
from src.infrastructure.persistence.postgres.repositories.event import SqlAlchemyEventRepository
from src.infrastructure.persistence.postgres.repositories.guardrail import SqlAlchemyGuardrailRepository
from src.infrastructure.persistence.postgres.repositories.metric import SqlAlchemyMetricRepository

pytestmark = pytest.mark.asyncio


class TestSqlAlchemyGuardrailRepository:
    async def _save_metric(self, session: AsyncSession) -> MetricId:
        event_id = EventTypeId(uuid7())
        event = Event(id=event_id, key="guardrail_evt", name="Guardrail Event")
        event_repo = SqlAlchemyEventRepository(session)
        await event_repo.save(event)
        await session.flush()

        metric_id = MetricId(uuid7())
        metric = Metric(
            id=metric_id,
            key="error_rate",
            name="Error Rate",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettings(event_id=event_id),
        )
        metric_repo = SqlAlchemyMetricRepository(session)
        await metric_repo.save(metric)
        await session.flush()
        return metric_id

    async def test_save_and_get_by_id(self, test_session: AsyncSession) -> None:
        metric_id = await self._save_metric(test_session)

        repo = SqlAlchemyGuardrailRepository(test_session)
        guardrail_id = GuardrailId(uuid7())
        guardrail = Guardrail(
            id=guardrail_id,
            metric_id=metric_id,
            threshold=Decimal("0.05"),
            observation_window=ObservationWindow(window=timedelta(seconds=600)),
            action=GuardrailAction.PAUSE,
        )

        await repo.save(guardrail)
        await test_session.flush()

        found = await repo.get_by_id(guardrail_id)

        assert found is not None
        assert found.id is not None
        assert found.id.value == IsUUID
        assert found.threshold == Decimal("0.05")
        assert found.action == GuardrailAction.PAUSE

    async def test_get_by_id_not_found(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyGuardrailRepository(test_session)

        found = await repo.get_by_id(GuardrailId(uuid7()))

        assert found is None
