from src.application.commands.feature_flag.create_feature_flag.dto import (
    CreateFeatureFlagInput,
    CreateFeatureFlagOutput,
)
from src.domain.feature_flag.entities import FeatureFlag
from src.domain.user.value_objects.user_id import UserId


def input_to_entity(dto: CreateFeatureFlagInput) -> FeatureFlag:
    return FeatureFlag(
        id=None,
        key=dto.key,
        value_type=dto.value_type,
        default_value=dto.default_value,
        owner_id=UserId(value=dto.owner_id) if dto.owner_id is not None else None,
        description=dto.description,
        metadata=dto.metadata,
    )


def entity_to_output(entity: FeatureFlag) -> CreateFeatureFlagOutput:
    return CreateFeatureFlagOutput(
        id=entity.id.value,  # type: ignore[union-attr]
        key=entity.key,
        value_type=entity.value_type,
        default_value=entity.default_value,
        owner_id=entity.owner_id.value if entity.owner_id is not None else None,
        description=entity.description,
        metadata=entity.metadata,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
