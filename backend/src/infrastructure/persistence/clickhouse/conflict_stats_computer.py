from __future__ import annotations

from typing import TYPE_CHECKING

from src.application.ports.conflict_stats_computer import ConflictStatsComputer
from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy
from src.domain.decision.value_objects.decision_status import DecisionStatus
from src.domain.report.value_objects.conflict_policy_stats import ConflictPolicyStats
from src.domain.report.value_objects.conflict_stats import ConflictStats

if TYPE_CHECKING:
    from datetime import datetime
    from uuid import UUID

    from asynch.connection import Connection


_STATUS_WIN_MAP: dict[DecisionStatus, ConflictPolicy] = {
    DecisionStatus.WIN_MUTUAL: ConflictPolicy.MUTUAL_EXCLUSION,
    DecisionStatus.WIN_PRIORITY: ConflictPolicy.PRIORITY_TIERS,
    DecisionStatus.WIN_BID: ConflictPolicy.BID_BASED,
}
_STATUS_LOSE_MAP: dict[DecisionStatus, ConflictPolicy] = {
    DecisionStatus.MUTUAL_CONFLICT_LOST: ConflictPolicy.MUTUAL_EXCLUSION,
    DecisionStatus.PRIORITY_CONFLICT_LOST: ConflictPolicy.PRIORITY_TIERS,
    DecisionStatus.BID_CONFLICT_LOST: ConflictPolicy.BID_BASED,
}


class ClickHouseConflictStatsComputer(ConflictStatsComputer):
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def compute_conflict_stats(
        self,
        experiment_id: UUID,
        start: datetime,
        end: datetime,
    ) -> ConflictStats | None:
        start_str = start.strftime("%Y-%m-%d %H:%M:%S")
        end_str = end.strftime("%Y-%m-%d %H:%M:%S")

        query = (
            "SELECT status, toUInt64(count()) as cnt"  # noqa: S608
            " FROM decisions_log"
            f" WHERE experiment_id = '{experiment_id!s}'"
            f" AND created_at >= '{start_str}'"
            f" AND created_at <= '{end_str}'"
            " GROUP BY status"
        )

        wins: dict[ConflictPolicy, int] = {}
        losses: dict[ConflictPolicy, int] = {}
        has_conflict_data = False

        async with self._connection.cursor() as cursor:
            await cursor.execute(query)
            rows = await cursor.fetchall()
            for status_str, count in rows:
                try:
                    status = DecisionStatus(status_str)
                except ValueError:
                    continue

                if status in _STATUS_WIN_MAP:
                    policy = _STATUS_WIN_MAP[status]
                    wins[policy] = wins.get(policy, 0) + count
                    has_conflict_data = True
                elif status in _STATUS_LOSE_MAP:
                    policy = _STATUS_LOSE_MAP[status]
                    losses[policy] = losses.get(policy, 0) + count
                    has_conflict_data = True

        if not has_conflict_data:
            return None

        all_policies = set(wins.keys()) | set(losses.keys())
        per_policy = tuple(
            ConflictPolicyStats(
                conflict_type=policy,
                win_count=wins.get(policy, 0),
                lose_count=losses.get(policy, 0),
            )
            for policy in sorted(all_policies, key=lambda p: p.value)
        )

        return ConflictStats(per_policy=per_policy)
