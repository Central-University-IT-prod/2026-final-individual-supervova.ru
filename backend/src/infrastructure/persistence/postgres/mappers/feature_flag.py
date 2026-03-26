from __future__ import annotations

from uuid6 import uuid7

from src.domain.feature_flag.entities import FeatureFlag
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.models.feature_flag import FeatureFlagModel


def feature_flag_model_to_entity(model: FeatureFlagModel) -> FeatureFlag:
    return FeatureFlag(
        id=FeatureFlagId(value=model.id),
        key=model.key,
        value_type=model.value_type,
        default_value=model.default_value,
        owner_id=UserId(value=model.owner_id) if model.owner_id else None,
        is_archived=model.is_archived,
        description=model.description,
        metadata=model.flag_metadata,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def feature_flag_entity_to_model(entity: FeatureFlag) -> FeatureFlagModel:
    return FeatureFlagModel(
        id=entity.id.value if entity.id else uuid7(),
        key=entity.key,
        value_type=entity.value_type,
        default_value=entity.default_value,
        owner_id=entity.owner_id.value if entity.owner_id is not None else None,
        is_archived=entity.is_archived,
        description=entity.description,
        flag_metadata=entity.metadata,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
