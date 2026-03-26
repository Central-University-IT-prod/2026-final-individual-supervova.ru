from src.application.commands.feature_flag.update_feature_flag.dto import (
    UpdateFeatureFlagOutput,
)
from src.domain.feature_flag.entities import FeatureFlag


def entity_to_output(entity: FeatureFlag) -> UpdateFeatureFlagOutput:
    return UpdateFeatureFlagOutput(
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
