from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import delete, select
from sqlalchemy.orm import selectinload

from src.domain.conflict_domain.value_objects.conflict_domain_assignment import ConflictDomainAssignment
from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId
from src.domain.experiment.repository.revision import ActiveRevisionData
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.experiment.value_objects.experiment.revision_id import RevisionId
from src.domain.targeting.value_objects.targeting_rule import TargetingRule
from src.infrastructure.persistence.postgres.mappers.experiment_revision import (
    revision_entity_to_model,
    revision_model_to_entity,
    variant_model_to_vo,
)
from src.infrastructure.persistence.postgres.models.experiment import ExperimentModel
from src.infrastructure.persistence.postgres.models.experiment_revision import (
    ExperimentRevisionModel,
)
from src.infrastructure.persistence.postgres.models.feature_flag import FeatureFlagModel
from src.infrastructure.persistence.postgres.models.guardrail import GuardrailModel
from src.infrastructure.persistence.postgres.models.metric import MetricModel
from src.infrastructure.persistence.postgres.models.targeting_rule import TargetingRuleModel
from src.infrastructure.persistence.postgres.models.variant import VariantModel

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from src.domain.experiment.entities.revision import ExperimentRevision
    from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId


def _revision_load_options() -> list[object]:
    return [
        selectinload(ExperimentRevisionModel.variants),
        selectinload(ExperimentRevisionModel.targeting_rule),
        selectinload(ExperimentRevisionModel.metrics),
        selectinload(ExperimentRevisionModel.guardrails),
    ]


class SqlAlchemyRevisionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, revision: ExperimentRevision) -> None:
        if revision.id is not None:
            await self._session.execute(
                delete(VariantModel).where(VariantModel.revision_id == revision.id.value)
            )
            await self._session.execute(
                delete(TargetingRuleModel).where(TargetingRuleModel.revision_id == revision.id.value)
            )
            await self._session.flush()
            self._session.expire_all()

        model = revision_entity_to_model(revision)

        if revision.metric_ids:
            raw_ids = [m.value for m in revision.metric_ids]
            metrics = await self._session.scalars(
                select(MetricModel).where(MetricModel.id.in_(raw_ids)),
            )
            model.metrics = list(metrics.all())
        else:
            model.metrics = []

        if revision.guardrail_ids:
            raw_ids = [g.value for g in revision.guardrail_ids]
            guardrails = await self._session.scalars(
                select(GuardrailModel).where(GuardrailModel.id.in_(raw_ids)),
            )
            model.guardrails = list(guardrails.all())
        else:
            model.guardrails = []

        await self._session.merge(model)

    async def get_current_revision_by_experiment_id(
        self,
        experiment_id: ExperimentId,
    ) -> ExperimentRevision | None:
        result = await self._session.scalar(
            select(ExperimentRevisionModel)
            .where(ExperimentRevisionModel.experiment_id == experiment_id.value)
            .order_by(ExperimentRevisionModel.config_version.desc())
            .limit(1)
            .options(*_revision_load_options()),
        )
        return revision_model_to_entity(result) if result else None

    async def get_current_status_by_feature_flag_id(
        self,
        feature_flag_id: FeatureFlagId,
    ) -> ExperimentStatus | None:
        result = await self._session.scalar(
            select(ExperimentRevisionModel.status)
            .join(ExperimentModel, ExperimentRevisionModel.experiment_id == ExperimentModel.id)
            .where(ExperimentModel.feature_flag_id == feature_flag_id.value)
            .order_by(ExperimentRevisionModel.config_version.desc())
            .limit(1),
        )
        if result is None:
            return None
        return ExperimentStatus(result)

    async def get_active_status_by_feature_flag_id(
        self,
        feature_flag_id: FeatureFlagId,
        exclude_experiment_id: ExperimentId | None = None,
    ) -> ExperimentStatus | None:
        stmt = (
            select(ExperimentRevisionModel.status)
            .join(ExperimentModel, ExperimentRevisionModel.experiment_id == ExperimentModel.id)
            .where(
                ExperimentModel.feature_flag_id == feature_flag_id.value,
                ExperimentRevisionModel.status.in_([ExperimentStatus.RUNNING, ExperimentStatus.PAUSED]),
            )
        )
        if exclude_experiment_id is not None:
            stmt = stmt.where(ExperimentModel.id != exclude_experiment_id.value)
        result = await self._session.scalar(stmt.limit(1))
        if result is None:
            return None
        return ExperimentStatus(result)

    async def get_active_by_flag_keys(
        self,
        flag_keys: list[str],
    ) -> list[ActiveRevisionData]:
        if not flag_keys:
            return []
        stmt = (
            select(ExperimentRevisionModel, ExperimentModel, FeatureFlagModel.key)
            .join(ExperimentModel, ExperimentModel.id == ExperimentRevisionModel.experiment_id)
            .join(FeatureFlagModel, FeatureFlagModel.id == ExperimentModel.feature_flag_id)
            .where(
                FeatureFlagModel.key.in_(flag_keys),
                ExperimentRevisionModel.status == ExperimentStatus.RUNNING,
            )
            .options(
                selectinload(ExperimentRevisionModel.variants),
                selectinload(ExperimentRevisionModel.targeting_rule),
                selectinload(ExperimentModel.conflict_domains),
            )
            .order_by(ExperimentModel.priority.desc(), ExperimentModel.created_at.asc())
        )
        result = await self._session.execute(stmt)
        rows = result.unique().all()
        active_data: list[ActiveRevisionData] = []
        for revision_model, experiment_model, flag_key in rows:
            targeting = None
            if revision_model.targeting_rule:
                targeting = TargetingRule(raw=revision_model.targeting_rule.raw)
            variants = [variant_model_to_vo(v) for v in revision_model.variants]
            conflict_domains = [
                ConflictDomainAssignment(
                    domain_id=ConflictDomainId(cd.id),
                    policy=cd.policy,
                )
                for cd in experiment_model.conflict_domains
            ]
            data = ActiveRevisionData(
                flag_key=flag_key,
                experiment_id=ExperimentId(experiment_model.id),
                revision_id=RevisionId(revision_model.id),
                audience_share=revision_model.audience_share,
                variants=variants,
                targeting_rule=targeting,
                priority=experiment_model.priority,
                bid=experiment_model.bid,
                conflict_domains=conflict_domains,
                is_rolling_back=revision_model.is_rolling_back,
            )
            active_data.append(data)
        return active_data

