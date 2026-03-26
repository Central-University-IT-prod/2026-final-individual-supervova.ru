from src.application.commands.conflict_domain.create_conflict_domain.dto import (
    CreateConflictDomainOutput,
)
from src.domain.conflict_domain.entities import ConflictDomain


def entity_to_output(entity: ConflictDomain) -> CreateConflictDomainOutput:
    return CreateConflictDomainOutput(
        conflict_domain_id=entity.id.value,  # type: ignore[union-attr]
        name=entity.name,
        policy=entity.policy,
        description=entity.description,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )
