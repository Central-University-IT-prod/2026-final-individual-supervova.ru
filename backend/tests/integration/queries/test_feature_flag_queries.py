from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from uuid6 import uuid7

from src.domain.feature_flag.exceptions import FeatureFlagNotFoundError
from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.models.feature_flag import FeatureFlagModel
from src.infrastructure.persistence.postgres.models.user import UserModel
from src.infrastructure.persistence.postgres.models.user_role import UserRoleModel
from src.infrastructure.persistence.postgres.queries.feature_flag.get_feature_flag import PostgresGetFeatureFlagQuery
from src.infrastructure.persistence.postgres.queries.feature_flag.list_feature_flags import (
    PostgresListFeatureFlagsQuery,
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


class TestPostgresGetFeatureFlagQuery:
    async def test_get_by_key(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        model = FeatureFlagModel(
            id=uuid7(),
            key="ff_get_query_test",
            value_type=FlagValueType.BOOLEAN,
            default_value=False,
            description="Test flag",
        )
        test_session.add(model)
        await test_session.flush()

        query = PostgresGetFeatureFlagQuery(uow)
        result = await query.execute(initiator_id=initiator, flag_id=model.id)

        assert result.key == "ff_get_query_test"
        assert result.owner is None

    async def test_get_by_key_with_owner(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        owner = UserModel(
            id=uuid7(), username="ff_owner_q", email="ff_owner_q@test.com", full_name="FF Owner", password_hash="hash"
        )
        test_session.add(owner)
        await test_session.flush()

        model = FeatureFlagModel(
            id=uuid7(),
            key="ff_owner_query_test",
            value_type=FlagValueType.STRING,
            default_value="default",
            description=None,
            owner_id=owner.id,
        )
        test_session.add(model)
        await test_session.flush()

        from src.application.queries.feature_flag.include import FeatureFlagInclude

        query = PostgresGetFeatureFlagQuery(uow)
        result = await query.execute(
            initiator_id=initiator, flag_id=model.id, include={FeatureFlagInclude.OWNER}
        )

        assert result.owner is not None
        assert result.owner.username == "ff_owner_q"

    async def test_get_by_key_not_found(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        query = PostgresGetFeatureFlagQuery(uow)

        with pytest.raises(FeatureFlagNotFoundError):
            await query.execute(initiator_id=initiator, flag_id=uuid7())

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

        query = PostgresGetFeatureFlagQuery(uow)

        with pytest.raises(NotEnoughPermissionError):
            await query.execute(initiator_id=UserId(user_id), flag_id=uuid7())


class TestPostgresListFeatureFlagsQuery:
    async def test_list(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        for i in range(3):
            test_session.add(
                FeatureFlagModel(
                    id=uuid7(),
                    key=f"ff_list_{i}_q",
                    value_type=FlagValueType.BOOLEAN,
                    default_value=True,
                    description=None,
                )
            )
        await test_session.flush()

        query = PostgresListFeatureFlagsQuery(uow)
        result = await query.execute(initiator_id=initiator, limit=10, offset=0)

        assert result.total >= 3
