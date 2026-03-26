from __future__ import annotations

import json
from typing import TYPE_CHECKING

from src.application.ports.event_occurrence import EventOccurrenceWriter, WriteResult

if TYPE_CHECKING:
    from collections.abc import Sequence
    from uuid import UUID

    from asynch.connection import Connection

    from src.domain.event.value_objects.event_occurrence import EventOccurrence


class ClickHouseEventOccurrenceWriter(EventOccurrenceWriter):
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def filter_new(self, occurrence_ids: Sequence[UUID]) -> set[UUID]:
        if not occurrence_ids:
            return set()

        ids_csv = ", ".join(f"'{oid}'" for oid in occurrence_ids)
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                f"SELECT occurence_id FROM event_occurrences WHERE occurence_id IN ({ids_csv})",  # noqa: S608
            )
            rows = await cursor.fetchall()

        existing: set[str] = {str(row[0]) for row in rows} if rows else set()
        return {oid for oid in occurrence_ids if str(oid) not in existing}

    async def add_batch(self, occurrences: Sequence[EventOccurrence]) -> WriteResult:
        if not occurrences:
            return WriteResult(accepted_count=0, duplicated_count=0)

        values_parts: list[str] = []
        for occ in occurrences:
            ts = occ.event_time.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            meta = json.dumps(occ.payload).replace("'", "\\'")
            values_parts.append(
                f"('{occ.occurrence_id.value}', '{occ.event_type_id.value}',"
                f" '{occ.decision_id.value}', '{occ.subject_id.value}',"
                f" '{ts}', '{meta}')"
            )

        query = (
            "INSERT INTO event_occurrences"  # noqa: S608
            " (occurence_id, event_type_id, decision_id,"
            "  subject_id, timestamp, metadata)"
            f" VALUES {', '.join(values_parts)}"
        )

        async with self._connection.cursor() as cursor:
            await cursor.execute(query)

        return WriteResult(accepted_count=len(occurrences), duplicated_count=0)
