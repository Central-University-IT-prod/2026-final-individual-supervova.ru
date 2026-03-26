import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from uuid6 import uuid7

from src.domain.conflict_domain.entities import ConflictDomain
from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId
from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy
from src.infrastructure.persistence.postgres.repositories.conflict_domain import SqlAlchemyConflictDomainRepository

pytestmark = pytest.mark.asyncio


class TestSqlAlchemyConflictDomainRepository:
    async def test_save(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyConflictDomainRepository(test_session)
        domain = ConflictDomain(
            id=ConflictDomainId(uuid7()),
            name="checkout_flow",
            policy=ConflictPolicy.MUTUAL_EXCLUSION,
            description="Checkout flow domain",
        )

        await repo.save(domain)
        await test_session.flush()
