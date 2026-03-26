from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.application.commands.event.batch_add_event_occurrences.dto import (
    BatchAddEventOccurrencesInput,
    BatchAddEventOccurrencesOutput,
)
from src.application.commands.event.batch_add_event_occurrences.handler import (
    BatchAddEventOccurrencesUsecase,
)
from src.domain.common.value_objects.value_type import ValueType
from src.domain.event.entities import EventParamSpec
from tests.unit.application.fixtures import (
    make_event,
    make_event_occurrence_input,
    mock_decision_cache,
    mock_occurrence_writer,
    mock_uow_with_events,
)

pytestmark = pytest.mark.asyncio


def _make_usecase(
    uow: MagicMock,
    writer: MagicMock,
    *,
    decision_cache: MagicMock | None = None,
) -> BatchAddEventOccurrencesUsecase:
    return BatchAddEventOccurrencesUsecase(
        uow=uow,
        occurrence_writer=writer,
        decision_cache=decision_cache or mock_decision_cache(),
    )


class TestBatchAddEventOccurrencesUsecase:
    async def test_empty_batch_returns_zeros(self) -> None:
        uow = mock_uow_with_events()
        writer = mock_occurrence_writer()

        usecase = _make_usecase(uow, writer)
        dto = BatchAddEventOccurrencesInput(occurrences=[])

        result = await usecase.execute(dto)

        assert isinstance(result, BatchAddEventOccurrencesOutput)
        assert result.accepted_count == 0
        assert result.duplicated_count == 0
        assert result.rejected_count == 0
        assert result.errors == []
        writer.add_batch.assert_not_called()

    async def test_success_single_occurrence(self) -> None:
        event = make_event(key="page_view")
        uow = mock_uow_with_events()
        uow.events.get_by_keys = AsyncMock(return_value=[event])

        writer = mock_occurrence_writer(accepted=1, duplicated=0)

        usecase = _make_usecase(uow, writer)
        item = make_event_occurrence_input(event_type_key="page_view")
        dto = BatchAddEventOccurrencesInput(occurrences=[item])

        result = await usecase.execute(dto)

        assert result.accepted_count == 1
        assert result.duplicated_count == 0
        assert result.rejected_count == 0
        assert result.errors == []
        writer.add_batch.assert_called_once()
        batch = writer.add_batch.call_args[0][0]
        assert len(batch) == 1
        assert batch[0].occurrence_id.value == item.event_id

    async def test_success_multiple_occurrences(self) -> None:
        event = make_event(key="page_view")
        uow = mock_uow_with_events()
        uow.events.get_by_keys = AsyncMock(return_value=[event])

        writer = mock_occurrence_writer(accepted=3, duplicated=0)

        usecase = _make_usecase(uow, writer)
        items = [
            make_event_occurrence_input(event_type_key="page_view"),
            make_event_occurrence_input(event_type_key="page_view"),
            make_event_occurrence_input(event_type_key="page_view"),
        ]
        dto = BatchAddEventOccurrencesInput(occurrences=items)

        result = await usecase.execute(dto)

        assert result.accepted_count == 3
        assert result.rejected_count == 0
        batch = writer.add_batch.call_args[0][0]
        assert len(batch) == 3

    async def test_unknown_event_type_rejected(self) -> None:
        uow = mock_uow_with_events()
        uow.events.get_by_keys = AsyncMock(return_value=[])

        writer = mock_occurrence_writer()

        usecase = _make_usecase(uow, writer)
        item = make_event_occurrence_input(event_type_key="non_existent")
        dto = BatchAddEventOccurrencesInput(occurrences=[item])

        result = await usecase.execute(dto)

        assert result.accepted_count == 0
        assert result.rejected_count == 1
        assert len(result.errors) == 1
        assert "Unknown event type" in result.errors[0].message
        writer.add_batch.assert_not_called()

    async def test_archived_event_type_rejected(self) -> None:
        event = make_event(key="old_event", is_archived=True)
        uow = mock_uow_with_events()
        uow.events.get_by_keys = AsyncMock(return_value=[event])

        writer = mock_occurrence_writer()

        usecase = _make_usecase(uow, writer)
        item = make_event_occurrence_input(event_type_key="old_event")
        dto = BatchAddEventOccurrencesInput(occurrences=[item])

        result = await usecase.execute(dto)

        assert result.accepted_count == 0
        assert result.rejected_count == 1
        assert "Unknown event type" in result.errors[0].message
        writer.add_batch.assert_not_called()

    async def test_duplicate_in_db_reported(self) -> None:
        event = make_event(key="page_view")
        uow = mock_uow_with_events()
        uow.events.get_by_keys = AsyncMock(return_value=[event])

        writer = mock_occurrence_writer(accepted=0, duplicated=1)

        usecase = _make_usecase(uow, writer)
        item = make_event_occurrence_input(event_type_key="page_view")
        dto = BatchAddEventOccurrencesInput(occurrences=[item])

        result = await usecase.execute(dto)

        assert result.accepted_count == 0
        assert result.duplicated_count == 1
        assert result.rejected_count == 0

    async def test_duplicate_within_batch_skipped(self) -> None:
        event = make_event(key="page_view")
        uow = mock_uow_with_events()
        uow.events.get_by_keys = AsyncMock(return_value=[event])

        writer = mock_occurrence_writer(accepted=1, duplicated=0)

        usecase = _make_usecase(uow, writer)
        same_event_id = "dup-id-123"
        items = [
            make_event_occurrence_input(event_type_key="page_view", event_id=same_event_id),
            make_event_occurrence_input(event_type_key="page_view", event_id=same_event_id),
        ]
        dto = BatchAddEventOccurrencesInput(occurrences=items)

        result = await usecase.execute(dto)

        assert result.accepted_count == 1
        assert result.duplicated_count == 1
        assert result.rejected_count == 0
        batch = writer.add_batch.call_args[0][0]
        assert len(batch) == 1

    async def test_mixed_batch_valid_invalid_duplicate(self) -> None:
        event = make_event(key="page_view")
        uow = mock_uow_with_events()
        uow.events.get_by_keys = AsyncMock(return_value=[event])

        writer = mock_occurrence_writer(accepted=1, duplicated=0)

        usecase = _make_usecase(uow, writer)
        same_event_id = "dup-id-456"
        items = [
            make_event_occurrence_input(event_type_key="page_view"),
            make_event_occurrence_input(event_type_key="unknown_event"),
            make_event_occurrence_input(event_type_key="page_view", event_id=same_event_id),
            make_event_occurrence_input(event_type_key="page_view", event_id=same_event_id),
        ]
        dto = BatchAddEventOccurrencesInput(occurrences=items)

        result = await usecase.execute(dto)

        assert result.accepted_count == 1
        assert result.duplicated_count == 1
        assert result.rejected_count == 1
        assert len(result.errors) == 1
        assert result.errors[0].index == 1
        batch = writer.add_batch.call_args[0][0]
        assert len(batch) == 2

    async def test_payload_valid_required_params(self) -> None:
        event = make_event(
            key="purchase",
            required_params=[
                EventParamSpec(name="amount", value_type=ValueType.DECIMAL),
                EventParamSpec(name="currency", value_type=ValueType.STRING),
            ],
        )
        uow = mock_uow_with_events()
        uow.events.get_by_keys = AsyncMock(return_value=[event])

        writer = mock_occurrence_writer(accepted=1, duplicated=0)

        usecase = _make_usecase(uow, writer)
        item = make_event_occurrence_input(
            event_type_key="purchase",
            payload={"amount": Decimal("19.99"), "currency": "USD"},
        )
        dto = BatchAddEventOccurrencesInput(occurrences=[item])

        result = await usecase.execute(dto)

        assert result.accepted_count == 1
        assert result.rejected_count == 0

    async def test_payload_missing_required_param_rejected(self) -> None:
        event = make_event(
            key="purchase",
            required_params=[
                EventParamSpec(name="amount", value_type=ValueType.DECIMAL),
                EventParamSpec(name="currency", value_type=ValueType.STRING),
            ],
        )
        uow = mock_uow_with_events()
        uow.events.get_by_keys = AsyncMock(return_value=[event])

        writer = mock_occurrence_writer()

        usecase = _make_usecase(uow, writer)
        item = make_event_occurrence_input(
            event_type_key="purchase",
            payload={"amount": Decimal("19.99")},
        )
        dto = BatchAddEventOccurrencesInput(occurrences=[item])

        result = await usecase.execute(dto)

        assert result.accepted_count == 0
        assert result.rejected_count == 1
        assert "Missing required param: 'currency'" in result.errors[0].message
        writer.add_batch.assert_not_called()

    async def test_payload_wrong_type_rejected(self) -> None:
        event = make_event(
            key="purchase",
            required_params=[
                EventParamSpec(name="amount", value_type=ValueType.DECIMAL),
            ],
        )
        uow = mock_uow_with_events()
        uow.events.get_by_keys = AsyncMock(return_value=[event])

        writer = mock_occurrence_writer()

        usecase = _make_usecase(uow, writer)
        item = make_event_occurrence_input(
            event_type_key="purchase",
            payload={"amount": "not_a_number"},
        )
        dto = BatchAddEventOccurrencesInput(occurrences=[item])

        result = await usecase.execute(dto)

        assert result.accepted_count == 0
        assert result.rejected_count == 1
        assert "expected decimal" in result.errors[0].message

    async def test_in_batch_dedup_optimization(self) -> None:
        event = make_event(key="click")
        uow = mock_uow_with_events()
        uow.events.get_by_keys = AsyncMock(return_value=[event])

        writer = mock_occurrence_writer(accepted=1, duplicated=0)

        usecase = _make_usecase(uow, writer)
        same_id = "triple-dup"
        items = [
            make_event_occurrence_input(event_type_key="click", event_id=same_id),
            make_event_occurrence_input(event_type_key="click", event_id=same_id),
            make_event_occurrence_input(event_type_key="click", event_id=same_id),
        ]
        dto = BatchAddEventOccurrencesInput(occurrences=items)

        result = await usecase.execute(dto)

        assert result.accepted_count == 1
        assert result.duplicated_count == 2
        batch = writer.add_batch.call_args[0][0]
        assert len(batch) == 1
