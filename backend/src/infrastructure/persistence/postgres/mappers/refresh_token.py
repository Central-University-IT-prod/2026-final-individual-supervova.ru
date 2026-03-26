from __future__ import annotations

from uuid6 import uuid7

from src.domain.user.entities.refresh_token import RefreshToken
from src.domain.user.value_objects.refresh_token_id import RefreshTokenId
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.models.refresh_token import (
    RefreshTokenModel,
)


def refresh_token_model_to_entity(model: RefreshTokenModel) -> RefreshToken:
    return RefreshToken(
        id=RefreshTokenId(value=model.id),
        user_id=UserId(value=model.user_id),
        token_hash=model.token_hash,
        expires_at=model.expires_at,
        is_revoked=model.is_revoked,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def refresh_token_entity_to_model(entity: RefreshToken) -> RefreshTokenModel:
    return RefreshTokenModel(
        id=entity.id.value if entity.id else uuid7(),
        user_id=entity.user_id.value,
        token_hash=entity.token_hash,
        expires_at=entity.expires_at,
        is_revoked=entity.is_revoked,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
