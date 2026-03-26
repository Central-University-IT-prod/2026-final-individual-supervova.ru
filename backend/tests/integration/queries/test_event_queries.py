from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from uuid6 import uuid7

from src.domain.event.exceptions import EventTypeNotFoundError
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.models.event import EventModel
from src.infrastructure.persistence.postgres.models.user import UserModel
from src.infrastructure.persistence.postgres.models.user_role import UserRoleModel
from src.infrastructure.persistence.postgres.queries.event.get_event import PostgresGetEventQuery
from src.infrastructure.persistence.postgres.queries.event.list_events import PostgresListEventsQuery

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


class TestPostgresGetEventQuery:
    async def test_get_by_key(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        model = EventModel(id=uuid7(), key="page_view_q", name="Page View", description="A page view")
        test_session.add(model)
        await test_session.flush()

        query = PostgresGetEventQuery(uow)
        result = await query.execute(initiator_id=initiator, key="page_view_q")

        assert result.key == "page_view_q"
        assert result.name == "Page View"

    async def test_get_by_key_not_found(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        query = PostgresGetEventQuery(uow)

        with pytest.raises(EventTypeNotFoundError):
            await query.execute(initiator_id=initiator, key="nonexistent_q")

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

        query = PostgresGetEventQuery(uow)

        with pytest.raises(NotEnoughPermissionError):
            await query.execute(initiator_id=UserId(user_id), key="any")


class TestPostgresListEventsQuery:
    async def test_list_events(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        for i in range(3):
            test_session.add(EventModel(id=uuid7(), key=f"evt_list_{i}", name=f"Event {i}"))
        await test_session.flush()

        query = PostgresListEventsQuery(uow)
        result = await query.execute(initiator_id=initiator, limit=10, offset=0)

        assert result.total >= 3
        assert len(result.items) >= 3

    async def test_list_events_excludes_archived(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        active = EventModel(id=uuid7(), key="active_evt_q", name="Active")
        archived = EventModel(id=uuid7(), key="archived_evt_q", name="Archived", is_archived=True)
        test_session.add_all([active, archived])
        await test_session.flush()

        query = PostgresListEventsQuery(uow)
        result = await query.execute(initiator_id=initiator, limit=100, offset=0, include_archived=False)
        keys = [item.key for item in result.items]

        assert "active_evt_q" in keys
        assert "archived_evt_q" not in keys

    async def test_list_events_includes_archived(self, test_session: AsyncSession, uow: SqlAlchemyUnitOfWork) -> None:
        initiator = await _create_viewer(test_session)
        test_session.add(EventModel(id=uuid7(), key="archived_inc_q", name="Archived", is_archived=True))
        await test_session.flush()

        query = PostgresListEventsQuery(uow)
        result = await query.execute(initiator_id=initiator, limit=100, offset=0, include_archived=True)
        keys = [item.key for item in result.items]

        assert "archived_inc_q" in keys
