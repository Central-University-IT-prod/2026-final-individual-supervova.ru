import pytest
from dirty_equals import IsUUID
from sqlalchemy.ext.asyncio import AsyncSession
from uuid6 import uuid7

from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.user.entities.user import User
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.repositories.user import SqlAlchemyUserRepository

pytestmark = pytest.mark.asyncio


class TestSqlAlchemyUserRepository:
    async def test_save_and_get_by_id(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyUserRepository(test_session)
        user_id = UserId(uuid7())
        user = User(
            id=user_id,
            username="alice",
            email="alice@example.com",
            full_name="Alice Wonderland",
            hashed_password=HashedString("hashed_pw"),
            roles={UserRole.VIEWER},
        )

        await repo.save(user)
        await test_session.flush()

        found = await repo.get_by_id(user_id)

        assert found is not None
        assert found.id is not None
        assert found.id.value == IsUUID
        assert found.username == "alice"
        assert found.email == "alice@example.com"
        assert found.full_name == "Alice Wonderland"
        assert UserRole.VIEWER in found.roles

    async def test_get_by_username(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyUserRepository(test_session)
        user = User(
            id=UserId(uuid7()),
            username="bob",
            email="bob@example.com",
            full_name="Bob Builder",
            hashed_password=HashedString("hashed_pw"),
            roles={UserRole.ADMIN},
        )

        await repo.save(user)
        await test_session.flush()

        found = await repo.get_by_username("bob")

        assert found is not None
        assert found.username == "bob"
        assert UserRole.ADMIN in found.roles

    async def test_get_by_id_not_found(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyUserRepository(test_session)

        found = await repo.get_by_id(UserId(uuid7()))

        assert found is None
