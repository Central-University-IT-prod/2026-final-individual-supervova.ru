from __future__ import annotations

from uuid6 import uuid7

from src.domain.conflict_domain.entities import ConflictDomain
from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId
from src.infrastructure.persistence.postgres.models.conflict_domain import (
    ConflictDomainModel,
)


def conflict_domain_model_to_entity(model: ConflictDomainModel) -> ConflictDomain:
    return ConflictDomain(
        id=ConflictDomainId(value=model.id),
        name=model.name,
        policy=model.policy,
        description=model.description,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def conflict_domain_entity_to_model(entity: ConflictDomain) -> ConflictDomainModel:
    return ConflictDomainModel(
        id=entity.id.value if entity.id else uuid7(),
        name=entity.name,
        policy=entity.policy,
        description=entity.description,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
