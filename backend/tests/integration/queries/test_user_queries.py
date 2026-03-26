from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from uuid6 import uuid7

from src.domain.user.exceptions.user import UserNotFoundError
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.models.user import UserModel
from src.infrastructure.persistence.postgres.models.user_role import UserRoleModel
from src.infrastructure.persistence.postgres.queries.user.get_current_user import PostgresGetCurrentUserQuery

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.asyncio


class TestPostgresGetCurrentUserQuery:
    async def test_get_without_includes(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        user_id = uuid7()
        user = UserModel(
            id=user_id,
            username="query_user",
            email="query_user@test.com",
            full_name="Query User",
            password_hash="hash",
        )
        test_session.add(user)
        await test_session.flush()

        query = PostgresGetCurrentUserQuery(uow)
        result = await query.execute(initiator_id=UserId(user_id))

        assert result.username == "query_user"
        assert result.email == "query_user@test.com"
        assert result.roles == ()
        assert result.approver_group is None

    async def test_get_with_roles(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        user_id = uuid7()
        user = UserModel(
            id=user_id,
            username="role_user_q",
            email="role_user_q@test.com",
            full_name="Role User",
            password_hash="hash",
        )
        test_session.add(user)
        await test_session.flush()

        role = UserRoleModel(id=uuid7(), user_id=user_id, role=UserRole.EXPERIMENTER.value)
        test_session.add(role)
        await test_session.flush()

        from src.application.queries.user.include import UserInclude

        query = PostgresGetCurrentUserQuery(uow)
        result = await query.execute(initiator_id=UserId(user_id), include={UserInclude.ROLES})

        assert UserRole.EXPERIMENTER in result.roles

    async def test_get_not_found(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        query = PostgresGetCurrentUserQuery(uow)

        with pytest.raises(UserNotFoundError):
            await query.execute(initiator_id=UserId(uuid7()))
