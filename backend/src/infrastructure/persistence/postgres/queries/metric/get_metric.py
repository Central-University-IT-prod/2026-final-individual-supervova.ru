from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.application.queries.metric.common_dto import (
    EventComputationSettingsDto,
    EventIncludedDto,
)
from src.application.queries.metric.get_metric.dto import GetMetricOutput
from src.domain.metric.exceptions import MetricNotFoundError
from src.domain.user.value_objects.permission import Permission
from src.infrastructure.persistence.postgres.models.metric import MetricModel
from src.infrastructure.persistence.postgres.queries.metric.include import MetricInclude

if TYPE_CHECKING:
    from src.domain.user.value_objects.user_id import UserId
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresGetMetricQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        key: str,
        include: frozenset[MetricInclude] = frozenset(),
    ) -> GetMetricOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.VIEW_METRICS)

            stmt = select(MetricModel).where(MetricModel.key == key).options(selectinload(MetricModel.required_events))
            if MetricInclude.EVENTS in include:
                stmt = stmt.options(
                    selectinload(MetricModel.event),
                    selectinload(MetricModel.denominator_event),
                )
            result = await uow.session.scalars(stmt)
            model = result.first()

        if model is None:
            msg = f"Metric with key '{key}' not found"
            raise MetricNotFoundError(msg)

        events: list[EventIncludedDto] = []
        if MetricInclude.EVENTS in include:
            if model.event:
                events.append(
                    EventIncludedDto(
                        id=model.event.id,
                        key=model.event.key,
                        name=model.event.name,
                        description=model.event.description,
                        is_archived=model.event.is_archived,
                        created_at=model.event.created_at,
                        updated_at=model.event.updated_at,
                    )
                )
            if model.denominator_event:
                events.append(
                    EventIncludedDto(
                        id=model.denominator_event.id,
                        key=model.denominator_event.key,
                        name=model.denominator_event.name,
                        description=model.denominator_event.description,
                        is_archived=model.denominator_event.is_archived,
                        created_at=model.denominator_event.created_at,
                        updated_at=model.denominator_event.updated_at,
                    )
                )
            for req_event in model.required_events:
                events.append(
                    EventIncludedDto(
                        id=req_event.id,
                        key=req_event.key,
                        name=req_event.name,
                        description=req_event.description,
                        is_archived=req_event.is_archived,
                        created_at=req_event.created_at,
                        updated_at=req_event.updated_at,
                    )
                )

        # deduplicate events by id just in case
        unique_events = {e.id: e for e in events}.values()

        return GetMetricOutput(
            id=model.id,
            key=model.key,
            name=model.name,
            computation_type=model.computation_type,
            aggregation_unit=model.aggregation_unit,
            computation_settings=EventComputationSettingsDto(
                event_id=model.event_id,
                denominator_event_id=model.denominator_event_id,
                require_events_ids=tuple(event.id for event in model.required_events),
                percentile_value=model.percentile_value,
                event_field_key=model.event_field_key,
                denominator_event_field_key=model.denominator_event_field_key,
            ),
            description=model.description,
            created_at=model.created_at,
            updated_at=model.updated_at,
            events=list(unique_events),
        )
