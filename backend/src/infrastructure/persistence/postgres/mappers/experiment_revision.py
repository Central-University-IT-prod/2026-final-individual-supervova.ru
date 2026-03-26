from __future__ import annotations

from uuid6 import uuid7

from src.domain.experiment.entities.revision import ExperimentRevision
from src.domain.experiment.value_objects import ExperimentId, ExperimentStatus, RevisionId, Variant
from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
from src.domain.metric.value_objects.metric_id import MetricId
from src.domain.targeting.value_objects.targeting_rule import TargetingRule
from src.infrastructure.persistence.postgres.models.experiment_revision import (
    ExperimentRevisionModel,
)
from src.infrastructure.persistence.postgres.models.targeting_rule import (
    TargetingRuleModel,
)
from src.infrastructure.persistence.postgres.models.variant import VariantModel


def variant_model_to_vo(model: VariantModel) -> Variant:
    return Variant(
        name=model.name,
        value=model.value,
        weight=model.weight,
        is_control=model.is_control,
    )


def revision_model_to_entity(model: ExperimentRevisionModel) -> ExperimentRevision:
    targeting: TargetingRule | None = None
    if model.targeting_rule is not None:
        targeting = TargetingRule(raw=model.targeting_rule.raw)

    return ExperimentRevision(
        id=RevisionId(value=model.id),
        experiment_id=ExperimentId(value=model.experiment_id),
        name=model.name,
        config_version=model.config_version,
        status=ExperimentStatus(model.status),
        audience_share=model.audience_share,
        variants=[variant_model_to_vo(v) for v in model.variants],
        description=model.description,
        targeting_rule=targeting,
        primary_metric_id=(MetricId(value=model.primary_metric_id) if model.primary_metric_id else None),
        metric_ids=[MetricId(value=m.id) for m in model.metrics],
        guardrail_ids=[GuardrailId(value=g.id) for g in model.guardrails],
        is_rolling_back=model.is_rolling_back,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def revision_entity_to_model(entity: ExperimentRevision) -> ExperimentRevisionModel:
    revision_id = entity.id.value if entity.id else uuid7()
    model = ExperimentRevisionModel(
        id=revision_id,
        experiment_id=entity.experiment_id.value,
        name=entity.name,
        config_version=entity.config_version,
        status=entity.status,
        audience_share=entity.audience_share,
        description=entity.description,
        is_rolling_back=entity.is_rolling_back,
        primary_metric_id=(entity.primary_metric_id.value if entity.primary_metric_id else None),
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )

    model.variants = [
        VariantModel(
            id=uuid7(),
            revision_id=revision_id,
            name=v.name,
            value=v.value,
            weight=v.weight,
            is_control=v.is_control,
        )
        for v in entity.variants
    ]

    if entity.targeting_rule is not None:
        model.targeting_rule = TargetingRuleModel(
            id=uuid7(),
            revision_id=revision_id,
            raw=entity.targeting_rule.raw,
        )

    return model
