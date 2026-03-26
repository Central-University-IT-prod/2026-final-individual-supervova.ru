from collections.abc import Sequence
from decimal import Decimal
from typing import cast

from src.application.commands.experiment.dto import (
    CompletionDecisionOutput,
    ExperimentDetailOutput,
    ReviewOutput,
    VariantOutput,
)
from src.application.commands.experiment.update_experiment.dto import UpdateVariantInput
from src.domain.common.value_objects.allowable_types import AllowableTypes
from src.domain.experiment.entities.experiment import Experiment
from src.domain.experiment.entities.review import ExperimentReview
from src.domain.experiment.entities.revision import ExperimentRevision
from src.domain.experiment.value_objects.experiment.variant import Variant


def _coerce_variant_value(raw: AllowableTypes) -> AllowableTypes:
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return Decimal(str(raw))
    return raw


def input_variants_to_domain(variant_inputs: list[UpdateVariantInput]) -> list[Variant]:
    return [
        Variant(
            name=vi.name,
            value=_coerce_variant_value(vi.value),
            weight=vi.weight,
            is_control=vi.is_control,
        )
        for vi in variant_inputs
    ]


def build_detail_output(
    experiment: Experiment,
    revision: ExperimentRevision,
    reviews: Sequence[ExperimentReview],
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
        reviews=[
            ReviewOutput(
                review_id=r.id.value,  # type: ignore[union-attr]
                action=r.action,
                approver_id=r.approver_id.value,
                comment=r.comment,
                created_at=r.created_at,
            )
            for r in reviews
        ],
        created_at=revision.created_at,
        updated_at=revision.updated_at,
    )
