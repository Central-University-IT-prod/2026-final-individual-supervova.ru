import pytest
from dirty_equals import IsUUID
from sqlalchemy.ext.asyncio import AsyncSession
from uuid6 import uuid7

from src.domain.event.entities import Event
from src.domain.event.value_objects.event_type_id import EventTypeId
from src.infrastructure.persistence.postgres.repositories.event import SqlAlchemyEventRepository

pytestmark = pytest.mark.asyncio


class TestSqlAlchemyEventRepository:
    async def test_save_and_get_by_key(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyEventRepository(test_session)
        event = Event(
            id=EventTypeId(uuid7()),
            key="page_view",
            name="Page View",
            description="User viewed a page",
        )

        await repo.save(event)
        await test_session.flush()

        found = await repo.get_by_key("page_view")

        assert found is not None
        assert found.id is not None
        assert found.id.value == IsUUID
        assert found.key == "page_view"
        assert found.name == "Page View"
        assert found.description == "User viewed a page"
        assert found.is_archived is False

    async def test_get_by_keys_multiple(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyEventRepository(test_session)
        event_a = Event(id=EventTypeId(uuid7()), key="click_button", name="Click Button")
        event_b = Event(id=EventTypeId(uuid7()), key="form_submit", name="Form Submit")

        await repo.save(event_a)
        await repo.save(event_b)
        await test_session.flush()

        found = await repo.get_by_keys(["click_button", "form_submit"])

        assert len(found) == 2
        found_keys = {e.key for e in found}
        assert found_keys == {"click_button", "form_submit"}

    async def test_get_by_keys_empty_list(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyEventRepository(test_session)

        found = await repo.get_by_keys([])

        assert found == []

    async def test_get_by_key_not_found(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyEventRepository(test_session)

        found = await repo.get_by_key("nonexistent_key")

        assert found is None
