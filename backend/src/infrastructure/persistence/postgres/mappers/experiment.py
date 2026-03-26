from __future__ import annotations

from uuid6 import uuid7

from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId
from src.domain.experiment.entities.experiment import Experiment
from src.domain.experiment.value_objects import (
    CompletionDecision,
    ExperimentId,
    Variant,
)
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.models.completion_decision import (
    CompletionDecisionModel,
)
from src.infrastructure.persistence.postgres.models.experiment import ExperimentModel


def _completion_decision_model_to_vo(
    model: CompletionDecisionModel,
) -> CompletionDecision:
    winner: Variant | None = None
    if model.winner_variant is not None:
        winner = Variant(
            name=model.winner_variant.name,
            value=model.winner_variant.value,
            weight=model.winner_variant.weight,
            is_control=model.winner_variant.is_control,
        )
    return CompletionDecision(
        reason=model.reason,
        comment=model.comment,
        winner_variant=winner,
    )


def experiment_model_to_entity(model: ExperimentModel) -> Experiment:
    completion: CompletionDecision | None = None
    if model.completion_decision is not None:
        completion = _completion_decision_model_to_vo(model.completion_decision)

    return Experiment(
        id=ExperimentId(value=model.id),
        feature_flag_id=FeatureFlagId(value=model.feature_flag_id),
        owner_id=UserId(value=model.owner_id),
        completion_decision=completion,
        priority=model.priority,
        bid=model.bid,
        conflict_domain_ids=[ConflictDomainId(value=cd.id) for cd in model.conflict_domains],
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def experiment_entity_to_model(entity: Experiment) -> ExperimentModel:
    experiment_id = entity.id.value if entity.id else uuid7()
    model = ExperimentModel(
        id=experiment_id,
        feature_flag_id=entity.feature_flag_id.value,
        owner_id=entity.owner_id.value,
        priority=entity.priority,
        bid=entity.bid,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )

    if entity.completion_decision is not None:
        model.completion_decision = CompletionDecisionModel(
            id=uuid7(),
            experiment_id=experiment_id,
            reason=entity.completion_decision.reason,
            comment=entity.completion_decision.comment,
            winner_variant_id=None,
        )

    return model
