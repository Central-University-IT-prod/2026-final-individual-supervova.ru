from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from src.application.queries.metric.common_dto import (
    EventComputationSettingsDto,
    EventIncludedDto,
)
from src.application.queries.metric.list_metrics.dto import (
    ListMetricsItem,
    ListMetricsOutput,
)
from src.domain.user.value_objects.permission import Permission
from src.infrastructure.persistence.postgres.models.metric import MetricModel
from src.infrastructure.persistence.postgres.queries.metric.include import MetricInclude

if TYPE_CHECKING:
    from src.domain.user.value_objects.user_id import UserId
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresListMetricsQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        limit: int,
        offset: int,
        include: frozenset[MetricInclude] = frozenset(),
    ) -> ListMetricsOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.VIEW_METRICS)

            count_stmt = select(func.count()).select_from(MetricModel)
            total = (await uow.session.scalar(count_stmt)) or 0

            stmt = (
                select(MetricModel)
                .options(selectinload(MetricModel.required_events))
                .order_by(MetricModel.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
            if MetricInclude.EVENTS in include:
                stmt = stmt.options(
                    selectinload(MetricModel.event),
                    selectinload(MetricModel.denominator_event),
                )
            result = await uow.session.scalars(stmt)
            models = result.unique().all()

        items = []
        for metric in models:
            events: list[EventIncludedDto] = []
            if MetricInclude.EVENTS in include:
                if metric.event:
                    events.append(
                        EventIncludedDto(
                            id=metric.event.id,
                            key=metric.event.key,
                            name=metric.event.name,
                            description=metric.event.description,
                            is_archived=metric.event.is_archived,
                            created_at=metric.event.created_at,
                            updated_at=metric.event.updated_at,
                        )
                    )
                if metric.denominator_event:
                    events.append(
                        EventIncludedDto(
                            id=metric.denominator_event.id,
                            key=metric.denominator_event.key,
                            name=metric.denominator_event.name,
                            description=metric.denominator_event.description,
                            is_archived=metric.denominator_event.is_archived,
                            created_at=metric.denominator_event.created_at,
                            updated_at=metric.denominator_event.updated_at,
                        )
                    )
                for req_event in metric.required_events:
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
            unique_events = {e.id: e for e in events}.values()

            items.append(
                ListMetricsItem(
                    id=metric.id,
                    key=metric.key,
                    name=metric.name,
                    computation_type=metric.computation_type,
                    aggregation_unit=metric.aggregation_unit,
                    computation_settings=EventComputationSettingsDto(
                        event_id=metric.event_id,
                        denominator_event_id=metric.denominator_event_id,
                        require_events_ids=tuple(event.id for event in metric.required_events),
                        percentile_value=metric.percentile_value,
                        event_field_key=metric.event_field_key,
                        denominator_event_field_key=metric.denominator_event_field_key,
                    ),
                    description=metric.description,
                    created_at=metric.created_at,
                    updated_at=metric.updated_at,
                    events=list(unique_events),
                )
            )

        return ListMetricsOutput(
            items=items,
            limit=limit,
            offset=offset,
            total=total,
        )
