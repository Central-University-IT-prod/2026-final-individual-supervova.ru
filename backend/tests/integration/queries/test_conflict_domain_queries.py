from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from uuid6 import uuid7

from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.models.conflict_domain import ConflictDomainModel
from src.infrastructure.persistence.postgres.models.user import UserModel
from src.infrastructure.persistence.postgres.models.user_role import UserRoleModel
from src.infrastructure.persistence.postgres.queries.conflict_domain.get_conflict_domain import (
    PostgresGetConflictDomainQuery,
)
from src.infrastructure.persistence.postgres.queries.conflict_domain.list_conflict_domains import (
    PostgresListConflictDomainsQuery,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.asyncio


async def _create_viewer(session: AsyncSession) -> UserId:
    user_id = uuid7()
    session.add(
        UserModel(
            id=user_id, username=f"viewer_{user_id}", email=f"v_{user_id}@t.com", full_name="V", password_hash="h"
        )
    )
    session.add(UserRoleModel(id=uuid7(), user_id=user_id, role="viewer"))
    await session.flush()
    return UserId(user_id)


class TestPostgresGetConflictDomainQuery:
    async def test_get_by_id(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        cd_id = uuid7()
        model = ConflictDomainModel(
            id=cd_id, name="checkout_cd_q", policy=ConflictPolicy.MUTUAL_EXCLUSION, description="Checkout domain"
        )
        test_session.add(model)
        await test_session.flush()

        query = PostgresGetConflictDomainQuery(uow)
        result = await query.execute(initiator_id=initiator, conflict_domain_id=cd_id)

        assert result is not None
        assert result.name == "checkout_cd_q"
        assert result.policy == ConflictPolicy.MUTUAL_EXCLUSION

    async def test_get_by_id_not_found(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        query = PostgresGetConflictDomainQuery(uow)
        result = await query.execute(initiator_id=initiator, conflict_domain_id=uuid7())

        assert result is None

    async def test_permission_denied(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        user_id = uuid7()
        test_session.add(
            UserModel(
                id=user_id,
                username=f"no_role_{user_id}",
                email=f"nr_{user_id}@t.com",
                full_name="NR",
                password_hash="h",
            )
        )
        await test_session.flush()

        query = PostgresGetConflictDomainQuery(uow)

        with pytest.raises(NotEnoughPermissionError):
            await query.execute(initiator_id=UserId(user_id), conflict_domain_id=uuid7())


class TestPostgresListConflictDomainsQuery:
    async def test_list(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        for i in range(3):
            test_session.add(
                ConflictDomainModel(id=uuid7(), name=f"domain_list_{i}_q", policy=ConflictPolicy.MUTUAL_EXCLUSION)
            )
        await test_session.flush()

        query = PostgresListConflictDomainsQuery(uow)
        result = await query.execute(initiator_id=initiator, limit=10, offset=0)

        assert result.total >= 3
        assert len(result.items) >= 3

    async def test_list_pagination(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        for i in range(5):
            test_session.add(
                ConflictDomainModel(id=uuid7(), name=f"domain_page_{i}_q", policy=ConflictPolicy.MUTUAL_EXCLUSION)
            )
        await test_session.flush()

        query = PostgresListConflictDomainsQuery(uow)
        result = await query.execute(initiator_id=initiator, limit=2, offset=0)

        assert len(result.items) == 2
        assert result.total >= 5
