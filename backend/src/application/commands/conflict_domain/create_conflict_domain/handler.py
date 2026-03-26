from __future__ import annotations

from typing import TYPE_CHECKING

from uuid6 import uuid7

from src.application.commands.conflict_domain.create_conflict_domain.mapper import (
    entity_to_output,
)
from src.domain.conflict_domain.entities import ConflictDomain
from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId
from src.domain.user.value_objects.permission import Permission

if TYPE_CHECKING:
    from src.application.commands.conflict_domain.create_conflict_domain.dto import (
        CreateConflictDomainInput,
        CreateConflictDomainOutput,
    )
    from src.application.interfaces.uow import UnitOfWork
    from src.domain.user.value_objects.user_id import UserId


class CreateConflictDomainUseCase:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(self, initiator_id: UserId, dto: CreateConflictDomainInput) -> CreateConflictDomainOutput:
        domain_id = ConflictDomainId(value=uuid7())
        domain = ConflictDomain(
            id=domain_id,
            name=dto.name,
            policy=dto.policy,
            description=dto.description,
        )

        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_EXPERIMENTS)
            await uow.conflict_domains.save(domain)
            await uow.commit()

        return entity_to_output(domain)
