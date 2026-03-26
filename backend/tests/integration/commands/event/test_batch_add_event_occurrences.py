from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, MagicMock

import pytest
from uuid6 import uuid7

from src.application.commands.event.batch_add_event_occurrences.dto import (
    BatchAddEventOccurrencesInput,
    EventOccurrenceItemInput,
)
from src.application.commands.event.batch_add_event_occurrences.handler import (
    BatchAddEventOccurrencesUsecase,
)
from tests.integration.commands.conftest import seed_event

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


def _make_occurrence(
    *,
    event_type_key: str = "page_view",
    decision_id: object | None = None,
    event_id: object | None = None,
    subject_id: object | None = None,
) -> EventOccurrenceItemInput:
    return EventOccurrenceItemInput(
        decision_id=decision_id or uuid7(),
        event_type_key=event_type_key,
        event_id=event_id or uuid7(),
        event_time=datetime.now(tz=UTC),
        subject_id=subject_id or uuid7(),
        payload={},
    )


def _make_writer(*, new_ids: set | None = None) -> MagicMock:
    writer = MagicMock()
    if new_ids is not None:
        writer.filter_new = AsyncMock(return_value=new_ids)
    else:
        writer.filter_new = AsyncMock(side_effect=set)

    write_result = MagicMock()
    write_result.accepted_count = 0
    write_result.duplicated_count = 0

    async def add_batch_side_effect(occurrences):
        result = MagicMock()
        result.accepted_count = len(occurrences)
        result.duplicated_count = 0
        return result

    writer.add_batch = AsyncMock(side_effect=add_batch_side_effect)
    return writer


def _make_cache(*, valid_decisions: set | None = None) -> MagicMock:
    cache = MagicMock()
    valid = valid_decisions or set()

    async def is_valid(subject_id, decision_id):
        return decision_id in valid

    cache.is_valid_decision = AsyncMock(side_effect=is_valid)
    return cache


def _build_usecase(
    uow: SqlAlchemyUnitOfWork,
    *,
    writer: MagicMock | None = None,
    cache: MagicMock | None = None,
) -> BatchAddEventOccurrencesUsecase:
    return BatchAddEventOccurrencesUsecase(
        uow=uow,
        occurrence_writer=writer or _make_writer(),
        decision_cache=cache or _make_cache(),
    )


class TestBatchAddEventOccurrences:
    async def test_empty_batch_returns_zeros(self, uow: SqlAlchemyUnitOfWork) -> None:
        usecase = _build_usecase(uow)
        dto = BatchAddEventOccurrencesInput(occurrences=[])

        result = await usecase.execute(dto)

        assert result.accepted_count == 0
        assert result.duplicated_count == 0
        assert result.rejected_count == 0
        assert result.errors == []

    async def test_single_valid_occurrence_accepted(self, uow: SqlAlchemyUnitOfWork) -> None:
        await seed_event(uow, key="batch_page_view", name="Page View")

        decision_id = uuid7()
        subject_id = uuid7()
        cache = _make_cache(valid_decisions={decision_id})

        usecase = _build_usecase(uow, cache=cache)
        occurrence = _make_occurrence(
            event_type_key="batch_page_view",
            decision_id=decision_id,
            subject_id=subject_id,
        )
        dto = BatchAddEventOccurrencesInput(occurrences=[occurrence])

        result = await usecase.execute(dto)

        assert result.accepted_count == 1
        assert result.rejected_count == 0

    async def test_unknown_event_type_rejected(self, uow: SqlAlchemyUnitOfWork) -> None:
        usecase = _build_usecase(uow)
        occurrence = _make_occurrence(event_type_key="nonexistent_event_type")
        dto = BatchAddEventOccurrencesInput(occurrences=[occurrence])

        result = await usecase.execute(dto)

        assert result.accepted_count == 0
        assert result.rejected_count == 1
        assert "Unknown event type" in result.errors[0].message

    async def test_archived_event_type_rejected(self, uow: SqlAlchemyUnitOfWork) -> None:
        await seed_event(uow, key="archived_event", name="Archived", is_archived=True)

        usecase = _build_usecase(uow)
        occurrence = _make_occurrence(event_type_key="archived_event")
        dto = BatchAddEventOccurrencesInput(occurrences=[occurrence])

        result = await usecase.execute(dto)

        assert result.accepted_count == 0
        assert result.rejected_count == 1

    async def test_invalid_decision_id_rejected(self, uow: SqlAlchemyUnitOfWork) -> None:
        await seed_event(uow, key="decision_check_event", name="Decision Check")

        cache = _make_cache(valid_decisions=set())
        usecase = _build_usecase(uow, cache=cache)
        occurrence = _make_occurrence(event_type_key="decision_check_event")
        dto = BatchAddEventOccurrencesInput(occurrences=[occurrence])

        result = await usecase.execute(dto)

        assert result.accepted_count == 0
        assert result.rejected_count == 1
        assert "Unknown decision_id" in result.errors[0].message

    async def test_duplicate_within_batch_deduplicated(self, uow: SqlAlchemyUnitOfWork) -> None:
        await seed_event(uow, key="dup_batch_event", name="Dup Batch")

        decision_id = uuid7()
        subject_id = uuid7()
        shared_event_id = uuid7()
        cache = _make_cache(valid_decisions={decision_id})

        usecase = _build_usecase(uow, cache=cache)
        occurrences = [
            _make_occurrence(
                event_type_key="dup_batch_event",
                decision_id=decision_id,
                subject_id=subject_id,
                event_id=shared_event_id,
            ),
            _make_occurrence(
                event_type_key="dup_batch_event",
                decision_id=decision_id,
                subject_id=subject_id,
                event_id=shared_event_id,
            ),
        ]
        dto = BatchAddEventOccurrencesInput(occurrences=occurrences)

        result = await usecase.execute(dto)

        assert result.accepted_count == 1
        assert result.duplicated_count == 1

    async def test_duplicate_in_storage_deduplicated(self, uow: SqlAlchemyUnitOfWork) -> None:
        await seed_event(uow, key="dup_storage_event", name="Dup Storage")

        decision_id = uuid7()
        subject_id = uuid7()
        existing_event_id = uuid7()

        writer = _make_writer(new_ids=set())
        cache = _make_cache(valid_decisions={decision_id})

        usecase = _build_usecase(uow, writer=writer, cache=cache)
        occurrence = _make_occurrence(
            event_type_key="dup_storage_event",
            decision_id=decision_id,
            subject_id=subject_id,
            event_id=existing_event_id,
        )
        dto = BatchAddEventOccurrencesInput(occurrences=[occurrence])

        result = await usecase.execute(dto)

        assert result.accepted_count == 0
        assert result.duplicated_count == 1

    async def test_mixed_batch(self, uow: SqlAlchemyUnitOfWork) -> None:
        await seed_event(uow, key="mixed_event", name="Mixed Event")

        decision_id = uuid7()
        subject_id = uuid7()
        shared_event_id = uuid7()
        cache = _make_cache(valid_decisions={decision_id})

        usecase = _build_usecase(uow, cache=cache)
        occurrences = [
            _make_occurrence(
                event_type_key="mixed_event",
                decision_id=decision_id,
                subject_id=subject_id,
            ),
            _make_occurrence(event_type_key="unknown_type"),
            _make_occurrence(
                event_type_key="mixed_event",
                decision_id=decision_id,
                subject_id=subject_id,
                event_id=shared_event_id,
            ),
            _make_occurrence(
                event_type_key="mixed_event",
                decision_id=decision_id,
                subject_id=subject_id,
                event_id=shared_event_id,
            ),
        ]
        dto = BatchAddEventOccurrencesInput(occurrences=occurrences)

        result = await usecase.execute(dto)

        assert result.accepted_count == 2
        assert result.duplicated_count == 1
        assert result.rejected_count == 1
        assert result.errors[0].index == 1

    async def test_multiple_event_types(self, uow: SqlAlchemyUnitOfWork) -> None:
        await seed_event(uow, key="multi_view", name="Multi View")
        await seed_event(uow, key="multi_purchase", name="Multi Purchase")

        decision_id = uuid7()
        subject_id = uuid7()
        cache = _make_cache(valid_decisions={decision_id})

        usecase = _build_usecase(uow, cache=cache)
        occurrences = [
            _make_occurrence(
                event_type_key="multi_view",
                decision_id=decision_id,
                subject_id=subject_id,
            ),
            _make_occurrence(
                event_type_key="multi_purchase",
                decision_id=decision_id,
                subject_id=subject_id,
            ),
        ]
        dto = BatchAddEventOccurrencesInput(occurrences=occurrences)

        result = await usecase.execute(dto)

        assert result.accepted_count == 2
        assert result.rejected_count == 0
