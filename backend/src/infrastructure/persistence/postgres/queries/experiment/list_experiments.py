from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Subquery, func, select
from sqlalchemy.orm import joinedload, selectinload

from src.application.queries.experiment.include import ExperimentInclude
from src.application.queries.experiment.list_experiments.dto import (
    ExperimentConflictDomainOutput,
    ExperimentFeatureFlagOutput,
    ExperimentGuardrailOutput,
    ExperimentMetricOutput,
    ExperimentOwnerOutput,
    ListExperimentsItem,
    ListExperimentsOutput,
)
from src.domain.user.value_objects.permission import Permission
from src.infrastructure.persistence.postgres.models.experiment import ExperimentModel
from src.infrastructure.persistence.postgres.models.experiment_revision import (
    ExperimentRevisionModel,
)
from src.infrastructure.persistence.postgres.models.feature_flag import FeatureFlagModel

if TYPE_CHECKING:
    from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
    from src.domain.user.value_objects.user_id import UserId
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresListExperimentsQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        limit: int,
        offset: int,
        status: ExperimentStatus | None = None,
        include: set[ExperimentInclude] | None = None,
    ) -> ListExperimentsOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.VIEW_EXPERIMENTS)
            include_set = include or set()

            latest_revision = self._latest_revision_subquery()
            total = await self._count_total(uow.session, latest_revision, status)
            rows = await self._fetch_rows(uow.session, latest_revision, status, limit, offset, include_set)

            items = [self._map_row(experiment, flag, revision, include_set) for experiment, flag, revision in rows]

        return ListExperimentsOutput(items=items, total=total, limit=limit, offset=offset)

    @staticmethod
    def _latest_revision_subquery() -> Subquery:
        return (
            select(
                ExperimentRevisionModel.experiment_id,
                func.max(ExperimentRevisionModel.config_version).label("max_version"),
            )
            .group_by(ExperimentRevisionModel.experiment_id)
            .subquery()
        )

    async def _count_total(
        self, session: AsyncSession, latest_revision: Subquery, status: ExperimentStatus | None
    ) -> int:
        count_stmt = (
            select(func.count())
            .select_from(ExperimentModel)
            .join(latest_revision, ExperimentModel.id == latest_revision.c.experiment_id)
            .join(
                ExperimentRevisionModel,
                (ExperimentModel.id == ExperimentRevisionModel.experiment_id)
                & (ExperimentRevisionModel.config_version == latest_revision.c.max_version),
            )
        )
        if status is not None:
            count_stmt = count_stmt.where(ExperimentRevisionModel.status == status)
        return (await session.scalar(count_stmt)) or 0

    async def _fetch_rows(
        self,
        session: AsyncSession,
        latest_revision: Subquery,
        status: ExperimentStatus | None,
        limit: int,
        offset: int,
        include_set: set[ExperimentInclude],
    ) -> list:
        stmt = (
            select(ExperimentModel, FeatureFlagModel, ExperimentRevisionModel)
            .join(FeatureFlagModel, ExperimentModel.feature_flag_id == FeatureFlagModel.id)
            .join(latest_revision, ExperimentModel.id == latest_revision.c.experiment_id)
            .join(
                ExperimentRevisionModel,
                (ExperimentModel.id == ExperimentRevisionModel.experiment_id)
                & (ExperimentRevisionModel.config_version == latest_revision.c.max_version),
            )
        )
        if status is not None:
            stmt = stmt.where(ExperimentRevisionModel.status == status)

        stmt = stmt.order_by(ExperimentModel.created_at.desc()).limit(limit).offset(offset)

        if ExperimentInclude.OWNER in include_set:
            stmt = stmt.options(joinedload(ExperimentModel.owner))
        if ExperimentInclude.CONFLICT_DOMAINS in include_set:
            stmt = stmt.options(selectinload(ExperimentModel.conflict_domains))
        if ExperimentInclude.METRICS in include_set:
            stmt = stmt.options(selectinload(ExperimentRevisionModel.metrics))
        if ExperimentInclude.GUARDRAILS in include_set:
            stmt = stmt.options(selectinload(ExperimentRevisionModel.guardrails))

        result = await session.execute(stmt)
        return result.unique().all()

    @staticmethod
    def _map_row(
        experiment: ExperimentModel,
        flag: FeatureFlagModel,
        revision: ExperimentRevisionModel,
        include_set: set[ExperimentInclude],
    ) -> ListExperimentsItem:
        owner_dto = None
        if ExperimentInclude.OWNER in include_set and experiment.owner:
            owner_dto = ExperimentOwnerOutput(
                user_id=experiment.owner.id,
                username=experiment.owner.username,
                email=experiment.owner.email,
                full_name=experiment.owner.full_name,
            )

        metric_dtos = None
        if ExperimentInclude.METRICS in include_set:
            metric_dtos = [
                ExperimentMetricOutput(
                    id=metric.id,
                    key=metric.key,
                    name=metric.name,
                    computation_type=metric.computation_type.value,
                    aggregation_unit=metric.aggregation_unit.value,
                    event_id=metric.event_id,
                    denominator_event_id=metric.denominator_event_id,
                    require_events_ids=tuple(event.id for event in metric.required_events),
                    description=metric.description,
                    percentile_value=metric.percentile_value,
                    created_at=metric.created_at,
                    updated_at=metric.updated_at,
                )
                for metric in revision.metrics
            ]

        guardrail_dtos = None
        if ExperimentInclude.GUARDRAILS in include_set:
            guardrail_dtos = [
                ExperimentGuardrailOutput(
                    id=guardrail.id,
                    metric_id=guardrail.metric_id,
                    threshold=guardrail.threshold,
                    observation_window_seconds=guardrail.observation_window_seconds,
                    action=guardrail.action.value,
                    created_at=guardrail.created_at,
                    updated_at=guardrail.updated_at,
                )
                for guardrail in revision.guardrails
            ]

        conflict_domain_dtos = None
        if ExperimentInclude.CONFLICT_DOMAINS in include_set:
            conflict_domain_dtos = [
                ExperimentConflictDomainOutput(
                    conflict_domain_id=domain.id,
                    name=domain.name,
                    policy=domain.policy.value,
                    description=domain.description,
                    created_at=domain.created_at,
                    updated_at=domain.updated_at,
                )
                for domain in experiment.conflict_domains
            ]

        feature_flag_dto = None
        if ExperimentInclude.FEATURE_FLAG in include_set:
            feature_flag_dto = ExperimentFeatureFlagOutput(
                id=flag.id,
                key=flag.key,
                value_type=flag.value_type,
                default_value=flag.default_value,
                description=flag.description,
                is_archived=flag.is_archived,
                created_at=flag.created_at,
                updated_at=flag.updated_at,
            )

        return ListExperimentsItem(
            experiment_id=experiment.id,
            revision_id=revision.id,
            flag_key=flag.key,
            owner_id=experiment.owner_id,
            name=revision.name,
            status=revision.status,
            config_version=revision.config_version,
            audience_share=revision.audience_share,
            created_at=experiment.created_at,
            updated_at=experiment.updated_at,
            owner=owner_dto,
            metrics=metric_dtos,
            guardrails=guardrail_dtos,
            conflict_domains=conflict_domain_dtos,
            feature_flag=feature_flag_dto,
        )
