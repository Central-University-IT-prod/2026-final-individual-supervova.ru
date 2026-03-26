from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from src.application.queries.experiment.get_experiment.dto import (
    CompletionDecisionOutput,
    ExperimentConflictDomainOutput,
    ExperimentFeatureFlagOutput,
    ExperimentGuardrailOutput,
    ExperimentMetricOutput,
    ExperimentOwnerOutput,
    GetExperimentOutput,
    VariantOutput,
)
from src.application.queries.experiment.include import ExperimentInclude
from src.infrastructure.persistence.postgres.models.experiment import ExperimentModel
from src.infrastructure.persistence.postgres.models.experiment_revision import (
    ExperimentRevisionModel,
)
from src.infrastructure.persistence.postgres.models.feature_flag import FeatureFlagModel

if TYPE_CHECKING:
    from uuid import UUID

    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresGetExperimentQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        experiment_id: UUID,
        include: set[ExperimentInclude] | None = None,
    ) -> GetExperimentOutput | None:
        include_set = include or set()

        async with self._uow as uow:
            stmt = self._build_statement(experiment_id, include_set)

            result = await uow.session.execute(stmt)
            row = result.first()

        if not row:
            return None

        experiment, flag, revision = row
        return self._map_to_output(experiment, flag, revision, include_set)

    def _build_statement(
        self,
        experiment_id: UUID,
        include_set: set[ExperimentInclude],
    ) -> select:
        stmt = (
            select(ExperimentModel, FeatureFlagModel, ExperimentRevisionModel)
            .join(FeatureFlagModel, ExperimentModel.feature_flag_id == FeatureFlagModel.id)
            .join(ExperimentRevisionModel, ExperimentModel.id == ExperimentRevisionModel.experiment_id)
            .where(ExperimentModel.id == experiment_id)
            .order_by(ExperimentRevisionModel.config_version.desc())
            .limit(1)
        )

        stmt = stmt.options(joinedload(ExperimentModel.completion_decision))
        if ExperimentInclude.OWNER in include_set:
            stmt = stmt.options(joinedload(ExperimentModel.owner))
        if ExperimentInclude.CONFLICT_DOMAINS in include_set:
            stmt = stmt.options(selectinload(ExperimentModel.conflict_domains))

        revision_options = [selectinload(ExperimentRevisionModel.variants)]
        if ExperimentInclude.METRICS in include_set:
            revision_options.append(selectinload(ExperimentRevisionModel.metrics))
        if ExperimentInclude.GUARDRAILS in include_set:
            revision_options.append(selectinload(ExperimentRevisionModel.guardrails))

        for opt in revision_options:
            stmt = stmt.options(opt)

        return stmt

    def _map_to_output(
        self,
        experiment: ExperimentModel,
        flag: FeatureFlagModel,
        revision: ExperimentRevisionModel,
        include_set: set[ExperimentInclude],
    ) -> GetExperimentOutput:
        owner_dto = None
        if ExperimentInclude.OWNER in include_set and experiment.owner:
            owner_dto = ExperimentOwnerOutput(
                user_id=experiment.owner.id,
                username=experiment.owner.username,
                email=experiment.owner.email,
                full_name=experiment.owner.full_name,
            )

        metric_dtos = None
        metric_ids: list = []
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
            metric_ids = [metric.id for metric in revision.metrics]

        guardrail_dtos = None
        guardrail_ids: list = []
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
            guardrail_ids = [guardrail.id for guardrail in revision.guardrails]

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

        variant_dtos = [
            VariantOutput(
                name=variant.name,
                value=variant.value,
                weight=variant.weight,
                is_control=variant.is_control,
            )
            for variant in revision.variants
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

        completion_decision_dto = None
        if experiment.completion_decision is not None:
            cd = experiment.completion_decision
            winner_name = cd.winner_variant.name if cd.winner_variant else None
            completion_decision_dto = CompletionDecisionOutput(
                reason=cd.reason.value,
                comment=cd.comment,
                winner_variant_name=winner_name,
            )

        return GetExperimentOutput(
            experiment_id=experiment.id,
            revision_id=revision.id,
            flag_key=flag.key,
            owner_id=experiment.owner_id,
            name=revision.name,
            status=revision.status,
            config_version=revision.config_version,
            audience_share=revision.audience_share,
            variants=variant_dtos,
            description=revision.description,
            primary_metric_id=revision.primary_metric_id,
            metric_ids=metric_ids,
            guardrail_ids=guardrail_ids,
            created_at=experiment.created_at,
            updated_at=experiment.updated_at,
            owner=owner_dto,
            metrics=metric_dtos,
            guardrails=guardrail_dtos,
            conflict_domains=conflict_domain_dtos,
            feature_flag=feature_flag_dto,
            completion_decision=completion_decision_dto,
        )
