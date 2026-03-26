import pytest
from dirty_equals import IsUUID
from sqlalchemy.ext.asyncio import AsyncSession
from uuid6 import uuid7

from src.domain.event.entities import Event
from src.domain.event.value_objects.event_type_id import EventTypeId
from src.domain.metric.entities import Metric
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType
from src.domain.metric.value_objects.event_computation_settings import EventComputationSettings
from src.domain.metric.value_objects.metric_id import MetricId
from src.infrastructure.persistence.postgres.repositories.event import SqlAlchemyEventRepository
from src.infrastructure.persistence.postgres.repositories.metric import SqlAlchemyMetricRepository

pytestmark = pytest.mark.asyncio


class TestSqlAlchemyMetricRepository:
    async def _save_event(self, session: AsyncSession) -> EventTypeId:
        event_id = EventTypeId(uuid7())
        event = Event(id=event_id, key="metric_event", name="Metric Event")
        event_repo = SqlAlchemyEventRepository(session)
        await event_repo.save(event)
        await session.flush()
        return event_id

    async def test_save_and_get_by_key(self, test_session: AsyncSession) -> None:
        event_id = await self._save_event(test_session)

        repo = SqlAlchemyMetricRepository(test_session)
        metric = Metric(
            id=MetricId(uuid7()),
            key="conversion_rate",
            name="Conversion Rate",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettings(event_id=event_id),
            description="Measures conversions",
        )

        await repo.save(metric)
        await test_session.flush()

        found = await repo.get_by_key("conversion_rate")

        assert found is not None
        assert found.id is not None
        assert found.id.value == IsUUID
        assert found.key == "conversion_rate"
        assert found.name == "Conversion Rate"
        assert found.computation_type == ComputationType.COUNT
        assert found.aggregation_unit == AggregationUnit.EVENT
        assert found.description == "Measures conversions"

    async def test_get_by_key_not_found(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyMetricRepository(test_session)

        found = await repo.get_by_key("nonexistent_metric")

        assert found is None
