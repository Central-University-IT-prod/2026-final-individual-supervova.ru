from __future__ import annotations

from typing import TYPE_CHECKING

from src.application.commands.event.batch_add_event_occurrences.dto import (
    BatchAddEventOccurrencesInput,
    BatchAddEventOccurrencesOutput,
    EventOccurrenceItemInput,
    RejectedOccurrenceError,
    RejectionReason,
)
from src.application.commands.event.batch_add_event_occurrences.mapper import (
    item_to_occurrence,
)
from src.domain.decision.value_objects.decision_id import DecisionId

if TYPE_CHECKING:
    from src.application.interfaces.uow import UnitOfWork
    from src.application.ports.decision_cache import DecisionCache
    from src.application.ports.event_occurrence import EventOccurrenceWriter
    from src.domain.event.entities import Event
    from src.domain.event.value_objects.event_occurrence import EventOccurrence


class BatchAddEventOccurrencesUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
        occurrence_writer: EventOccurrenceWriter,
        decision_cache: DecisionCache,
    ) -> None:
        self._uow = uow
        self._writer = occurrence_writer
        self._decision_cache = decision_cache

    async def execute(
        self,
        dto: BatchAddEventOccurrencesInput,
    ) -> BatchAddEventOccurrencesOutput:
        if not dto.occurrences:
            return BatchAddEventOccurrencesOutput(
                accepted_count=0,
                duplicated_count=0,
                rejected_count=0,
                errors=[],
            )

        unique_keys = {item.event_type_key for item in dto.occurrences}
        event_key_dict = await self._resolve_event_types(unique_keys)

        errors: list[RejectedOccurrenceError] = []
        validated_items: list[tuple[int, EventOccurrenceItemInput]] = []
        already_seen: set[str] = set()
        in_batch_dup_count = 0

        for index, item in enumerate(dto.occurrences):
            rejection = self._validate_item(item, event_key_dict, index)
            if rejection is not None:
                errors.append(rejection)
                continue

            if item.event_id in already_seen:
                in_batch_dup_count += 1
                continue
            already_seen.add(item.event_id)

            validated_items.append((index, item))

        if not validated_items:
            return BatchAddEventOccurrencesOutput(
                accepted_count=0,
                duplicated_count=in_batch_dup_count,
                rejected_count=len(errors),
                errors=errors,
            )

        candidate_ids = [item.event_id for _, item in validated_items]
        new_ids = await self._writer.filter_new(candidate_ids)
        duplicate_count = len(candidate_ids) - len(new_ids)

        events_not_duplicate = [(index, item) for index, item in validated_items if item.event_id in new_ids]

        accepted_occurrences: list[EventOccurrence] = []
        for index, item in events_not_duplicate:
            is_valid = await self._decision_cache.is_valid_decision(
                subject_id=item.subject_id,
                decision_id=item.decision_id,
            )
            if not is_valid:
                errors.append(
                    RejectedOccurrenceError(
                        index=index,
                        event_id=item.event_id,
                        reason=RejectionReason.UNKNOWN_DECISION_ID,
                        message=f"Unknown decision_id: '{item.decision_id}'",
                    )
                )
                continue

            event = event_key_dict[item.event_type_key]
            decision_id = DecisionId(item.decision_id)
            occurrence = item_to_occurrence(item, decision_id, event.id)
            accepted_occurrences.append(occurrence)

        if not accepted_occurrences:
            return BatchAddEventOccurrencesOutput(
                accepted_count=0,
                duplicated_count=in_batch_dup_count + duplicate_count,
                rejected_count=len(errors),
                errors=errors,
            )

        write_result = await self._writer.add_batch(accepted_occurrences)

        return BatchAddEventOccurrencesOutput(
            accepted_count=write_result.accepted_count,
            duplicated_count=in_batch_dup_count + duplicate_count + write_result.duplicated_count,
            rejected_count=len(errors),
            errors=errors,
        )

    async def _resolve_event_types(
        self,
        keys: set[str],
    ) -> dict[str, Event]:
        async with self._uow as uow:
            events = await uow.events.get_by_keys(list(keys))
        return {event.key: event for event in events if not event.is_archived and event.id is not None}

    @staticmethod
    def _validate_item(
        item: EventOccurrenceItemInput,
        event_map: dict[str, Event],
        index: int,
    ) -> RejectedOccurrenceError | None:
        event = event_map.get(item.event_type_key)
        if event is None:
            return RejectedOccurrenceError(
                index=index,
                event_id=item.event_id,
                reason=RejectionReason.UNKNOWN_EVENT_TYPE,
                message=f"Unknown event type: '{item.event_type_key}'",
            )

        payload_errors = event.validate_payload(item.payload)
        if payload_errors:
            return RejectedOccurrenceError(
                index=index,
                event_id=item.event_id,
                reason=RejectionReason.VALIDATION_ERROR,
                message="; ".join(payload_errors),
            )

        return None
