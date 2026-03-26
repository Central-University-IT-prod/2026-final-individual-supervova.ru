from decimal import Decimal
from typing import cast

from uuid6 import uuid7

from src.application.commands.experiment.create_experiment.dto import (
    CreateExperimentInput,
)
from src.application.commands.experiment.dto import (
    CompletionDecisionOutput,
    ExperimentDetailOutput,
    VariantOutput,
)
from src.domain.experiment.entities.experiment import Experiment
from src.domain.experiment.entities.revision import ExperimentRevision
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.experiment.value_objects.experiment.revision_id import RevisionId
from src.domain.experiment.value_objects.experiment.variant import Variant
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
from src.domain.metric.value_objects.metric_id import MetricId
from src.domain.user.value_objects.user_id import UserId


def _coerce_variant_value(raw: str | float | bool | Decimal) -> str | float | bool | Decimal:
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return Decimal(str(raw))
    return raw


def input_to_experiment(owner_id: UserId, flag_id: FeatureFlagId) -> Experiment:
    return Experiment(
        id=ExperimentId(value=uuid7()),
        feature_flag_id=flag_id,
        owner_id=owner_id,
    )


def input_to_revision(
    dto: CreateExperimentInput,
    experiment_id: ExperimentId,
    metric_ids: list[MetricId],
    guardrail_ids: list[GuardrailId],
    primary_metric_id: MetricId | None,
) -> ExperimentRevision:
    variants = [
        Variant(
            name=v.name,
            value=_coerce_variant_value(v.value),
            weight=v.weight,
            is_control=v.is_control,
        )
        for v in dto.variants
    ]
    return ExperimentRevision(
        id=RevisionId(value=uuid7()),
        experiment_id=experiment_id,
        name=dto.name,
        config_version=1,
        status=ExperimentStatus.DRAFT,
        audience_share=dto.audience_share,
        variants=variants,
        description=dto.description,
        primary_metric_id=primary_metric_id,
        metric_ids=metric_ids,
        guardrail_ids=guardrail_ids,
    )


def build_detail_output(
    experiment: Experiment,
    revision: ExperimentRevision,
) -> ExperimentDetailOutput:
    completion = None
    if experiment.completion_decision is not None:
        cd = experiment.completion_decision
        completion = CompletionDecisionOutput(
            reason=cd.reason.value,
            comment=cd.comment,
            winner_variant_name=cd.winner_variant.name if cd.winner_variant else None,
        )

    return ExperimentDetailOutput(
        experiment_id=experiment.id.value,  # type: ignore[union-attr]
        revision_id=revision.id.value,  # type: ignore[union-attr]
        feature_flag_id=experiment.feature_flag_id.value,
        owner_id=experiment.owner_id.value,
        name=revision.name,
        status=revision.status,
        config_version=revision.config_version,
        audience_share=revision.audience_share,
        variants=[
            VariantOutput(
                name=v.name,
                value=cast("str | int | float | bool | Decimal", v.value),
                weight=v.weight,
                is_control=v.is_control,
            )
            for v in revision.variants
        ],
        description=revision.description,
        primary_metric_id=revision.primary_metric_id.value if revision.primary_metric_id else None,
        metric_ids=[mid.value for mid in revision.metric_ids],
        guardrail_ids=[gid.value for gid in revision.guardrail_ids],
        priority=experiment.priority,
        bid=experiment.bid,
        completion_decision=completion,
        reviews=[],
        created_at=revision.created_at,
        updated_at=revision.updated_at,
    )
