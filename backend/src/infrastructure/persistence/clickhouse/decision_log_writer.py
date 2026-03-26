from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from asynch.cursors import DictCursor

from src.application.ports.decision_log_writer import DecisionLogWriter

if TYPE_CHECKING:
    from asynch.connection import Connection

    from src.domain.decision.entities import Decision

_VARIANT_ID_NAMESPACE = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")


def _variant_id(variant_name: str) -> str:
    return str(uuid.uuid5(_VARIANT_ID_NAMESPACE, variant_name))


class ClickHouseDecisionLogWriter(DecisionLogWriter):
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def log_decision(self, decision: Decision) -> None:
        if not decision.flag_results:
            return

        params = [
            {
                "decision_id": str(decision.id.value),
                "subject_id": str(decision.subject.subject_id),
                "flag_id": str(result.feature_flag_id.value),
                "experiment_id": str(result.experiment_id.value) if result.experiment_id else None,
                "variant_id": _variant_id(result.variant.name) if result.variant else None,
                "status": result.status.value,
                "created_at": decision.created_at,
            }
            for result in decision.flag_results
        ]

        async with self._connection.cursor(cursor=DictCursor) as cursor:
            await cursor.execute(
                "INSERT INTO decisions_log"
                " (decision_id, subject_id, flag_id,"
                "  experiment_id, variant_id, status, created_at)"
                " VALUES",
                params,
            )
