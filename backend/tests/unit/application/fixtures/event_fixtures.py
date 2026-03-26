from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock

from uuid6 import uuid7

from src.application.commands.event.batch_add_event_occurrences.dto import (
    EventOccurrenceItemInput,
)
from src.application.ports.event_occurrence import WriteResult
from src.domain.event.entities import Event, EventParamSpec
from src.domain.event.value_objects.event_type_id import EventTypeId
from tests.unit.application.fixtures.user_fixtures import mock_uow


def make_event(
    *,
    key: str = "test_event",
    name: str = "Test Event",
    description: str | None = "Test description",
    is_archived: bool = False,
    event_id: EventTypeId | None = None,
    required_params: list[EventParamSpec] | None = None,
) -> Event:
    return Event(
        id=event_id or EventTypeId(uuid7()),
        key=key,
        name=name,
        description=description,
        is_archived=is_archived,
        required_params=required_params or [],
    )


def make_event_occurrence_input(
    *,
    decision_id: Any | None = None,
    event_type_key: str = "test_event",
    event_id: str | None = None,
    event_time: datetime | None = None,
    subject_id: str | None = None,
    payload: dict[str, Any] | None = None,
) -> EventOccurrenceItemInput:
    return EventOccurrenceItemInput(
        decision_id=decision_id or uuid7(),
        event_type_key=event_type_key,
        event_id=event_id or str(uuid7()),
        event_time=event_time or datetime.now(tz=UTC),
        subject_id=subject_id or "default_subject",
        payload=payload or {},
    )


def mock_uow_with_events(uow: MagicMock | None = None) -> MagicMock:
    if uow is None:
        uow = mock_uow()
    uow.events = MagicMock()
    uow.events.save = AsyncMock()
    uow.events.get_by_key = AsyncMock(return_value=None)
    uow.events.get_by_keys = AsyncMock(return_value=[])
    uow.events.get_by_id = AsyncMock(return_value=None)
    uow.events.validate = AsyncMock()
    return uow


def mock_occurrence_writer(
    accepted: int = 0,
    duplicated: int = 0,
) -> MagicMock:
    writer = MagicMock()
    writer.filter_new = AsyncMock(side_effect=set)
    writer.add_batch = AsyncMock(
        return_value=WriteResult(accepted_count=accepted, duplicated_count=duplicated),
    )
    return writer


def mock_decision_cache(*, valid: bool = True) -> MagicMock:
    cache = MagicMock()
    cache.is_valid_decision = AsyncMock(return_value=valid)
    cache.add_decision = AsyncMock(return_value=None)
    return cache


def mock_guardrail_checker() -> MagicMock:
    checker = MagicMock()
    checker.check_active_guardrails = AsyncMock()
    return checker
