from __future__ import annotations

from uuid6 import uuid7

from src.domain.decision.entities import Decision
from src.domain.decision.value_objects.decision_id import DecisionId
from src.domain.decision.value_objects.flag_decision_result import FlagDecisionResult
from src.domain.decision.value_objects.subject_context import SubjectContext
from src.domain.experiment.value_objects import ExperimentId, Variant
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from src.infrastructure.persistence.postgres.models.decision import DecisionModel
from src.infrastructure.persistence.postgres.models.decision_flag_result import (
    DecisionFlagResultModel,
)


def _flag_result_model_to_vo(model: DecisionFlagResultModel) -> FlagDecisionResult:
    variant: Variant | None = None
    if model.variant is not None:
        variant = Variant(
            name=model.variant.name,
            value=model.variant.value,
            weight=model.variant.weight,
            is_control=model.variant.is_control,
        )
    return FlagDecisionResult(
        feature_flag_id=FeatureFlagId(value=model.feature_flag_id),
        value=model.value,
        experiment_id=(ExperimentId(value=model.experiment_id) if model.experiment_id else None),
        variant=variant,
    )


def decision_model_to_entity(model: DecisionModel) -> Decision:
    return Decision(
        id=DecisionId(value=model.id),
        subject=SubjectContext(
            subject_id=model.subject_id,
            attributes=model.subject_attributes,
        ),
        flag_results=[_flag_result_model_to_vo(fr) for fr in model.flag_results],
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def _flag_result_vo_to_model(
    result: FlagDecisionResult,
    decision_id: object,
) -> DecisionFlagResultModel:
    return DecisionFlagResultModel(
        id=uuid7(),
        decision_id=decision_id,
        feature_flag_id=result.feature_flag_id.value,
        value=result.value,
        experiment_id=result.experiment_id.value if result.experiment_id else None,
        variant_id=None,
    )


def decision_entity_to_model(entity: Decision) -> DecisionModel:
    decision_id = entity.id.value
    model = DecisionModel(
        id=decision_id,
        subject_id=entity.subject.subject_id,
        subject_attributes=entity.subject.attributes,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
    model.flag_results = [_flag_result_vo_to_model(fr, decision_id) for fr in entity.flag_results]
    return model
