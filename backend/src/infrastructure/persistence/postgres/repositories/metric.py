from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.domain.metric.exceptions import MetricNotFoundError
from src.infrastructure.persistence.postgres.mappers.metric import (
    metric_entity_to_model,
    metric_model_to_entity,
)
from src.infrastructure.persistence.postgres.models.event import EventModel
from src.infrastructure.persistence.postgres.models.metric import MetricModel

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession

    from src.domain.metric.entities import Metric
    from src.domain.metric.value_objects import MetricId


class SqlAlchemyMetricRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, metric: Metric) -> Metric:
        model = metric_entity_to_model(metric)

        if metric.computation_settings.require_events_ids:
            raw_ids = [eid.value for eid in metric.computation_settings.require_events_ids]
            events = await self._session.scalars(
                select(EventModel).where(EventModel.id.in_(raw_ids)),
            )
            model.required_events = list(events.all())
        else:
            model.required_events = []

        merged = await self._session.merge(model)
        return metric_model_to_entity(merged)

    async def get_by_key(self, key: str) -> Metric | None:
        result = await self._session.scalar(
            select(MetricModel).where(MetricModel.key == key).options(selectinload(MetricModel.required_events)),
        )
        return metric_model_to_entity(result) if result else None

    async def get_by_id(self, metric_id: MetricId) -> Metric | None:
        result = await self._session.scalar(
            select(MetricModel)
            .where(MetricModel.id == metric_id.value)
            .options(selectinload(MetricModel.required_events)),
        )
        return metric_model_to_entity(result) if result else None

    async def get_by_ids(self, ids: Sequence[MetricId]) -> Sequence[Metric]:
        if not ids:
            return []
        raw_ids = [mid.value for mid in ids]
        stmt = select(MetricModel).where(MetricModel.id.in_(raw_ids)).options(selectinload(MetricModel.required_events))
        result = await self._session.scalars(stmt)
        return [metric_model_to_entity(m) for m in result.all()]

    async def ensure_exists(self, ids: Sequence[MetricId]) -> None:
        if not ids:
            return
        raw_ids = [mid.value for mid in ids]
        stmt = select(MetricModel.id).where(MetricModel.id.in_(raw_ids))
        result = await self._session.scalars(stmt)
        found_ids = set(result.all())
        for mid in ids:
            if mid.value not in found_ids:
                msg = f"Metric with id {mid.value} not found"
                raise MetricNotFoundError(msg)
