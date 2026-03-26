from datetime import UTC

import pytest
from dirty_equals import IsNow
from uuid6 import uuid7

from src.domain.event.entities import Event
from src.domain.event.exceptions import InvalidEventTypeDataError
from src.domain.event.value_objects.event_type_id import EventTypeId


def _event_id() -> EventTypeId:
    return EventTypeId(uuid7())


class TestEventCreation:
    def test_valid_event(self) -> None:
        event = Event(
            id=_event_id(),
            key="valid_key",
            name="Valid Event",
            description="Desc",
        )
        assert event.key == "valid_key"
        assert event.name == "Valid Event"
        assert event.description == "Desc"
        assert event.is_archived is False

    def test_valid_event_minimal(self) -> None:
        event = Event(
            id=_event_id(),
            key="min_key",
            name="Name",
        )
        assert event.description is None
        assert event.is_archived is False

    def test_key_too_short_raises(self) -> None:
        with pytest.raises(InvalidEventTypeDataError, match="key must start"):
            Event(
                id=_event_id(),
                key="ab",
                name="Some",
            )

    def test_key_starts_with_uppercase_raises(self) -> None:
        with pytest.raises(InvalidEventTypeDataError, match="lowercase"):
            Event(
                id=_event_id(),
                key="Invalid",
                name="Some",
            )

    def test_key_contains_invalid_char_raises(self) -> None:
        with pytest.raises(InvalidEventTypeDataError, match="lowercase"):
            Event(
                id=_event_id(),
                key="invalid-key",
                name="Some",
            )

    def test_name_empty_raises(self) -> None:
        with pytest.raises(InvalidEventTypeDataError, match="name must not"):
            Event(
                id=_event_id(),
                key="valid_key",
                name="",
            )

    def test_name_whitespace_only_raises(self) -> None:
        with pytest.raises(InvalidEventTypeDataError, match="name must not"):
            Event(
                id=_event_id(),
                key="valid_key",
                name="   ",
            )


class TestEventSetName:
    def test_set_name_ok(self) -> None:
        event = Event(
            id=_event_id(),
            key="valid_key",
            name="Old",
        )
        event.set_name("New Name")
        assert event.name == "New Name"
        assert event.updated_at == IsNow(tz=UTC)

    def test_set_name_strips_whitespace(self) -> None:
        event = Event(
            id=_event_id(),
            key="valid_key",
            name="Old",
        )
        event.set_name("  New  ")
        assert event.name == "New"
        assert event.updated_at == IsNow(tz=UTC)

    def test_set_name_empty_raises(self) -> None:
        event = Event(
            id=_event_id(),
            key="valid_key",
            name="Old",
        )
        with pytest.raises(InvalidEventTypeDataError, match="name must not"):
            event.set_name("")


class TestEventSetDescription:
    def test_set_description(self) -> None:
        event = Event(
            id=_event_id(),
            key="valid_key",
            name="N",
        )
        event.set_description("New desc")
        assert event.description == "New desc"
        assert event.updated_at == IsNow(tz=UTC)

    def test_set_description_none(self) -> None:
        event = Event(
            id=_event_id(),
            key="valid_key",
            name="N",
            description="Old",
        )
        event.set_description(None)
        assert event.description is None
        assert event.updated_at == IsNow(tz=UTC)


class TestEventSetIsArchived:
    def test_set_is_archived_true(self) -> None:
        event = Event(
            id=_event_id(),
            key="valid_key",
            name="N",
            is_archived=False,
        )
        event.set_is_archived(True)
        assert event.is_archived is True
        assert event.updated_at == IsNow(tz=UTC)

    def test_set_is_archived_false(self) -> None:
        event = Event(
            id=_event_id(),
            key="valid_key",
            name="N",
            is_archived=True,
        )
        event.set_is_archived(False)
        assert event.is_archived is False
        assert event.updated_at == IsNow(tz=UTC)


class TestEventArchive:
    def test_archive_sets_is_archived(self) -> None:
        event = Event(
            id=_event_id(),
            key="valid_key",
            name="N",
            is_archived=False,
        )
        event.archive()
        assert event.is_archived is True
        assert event.updated_at == IsNow(tz=UTC)
