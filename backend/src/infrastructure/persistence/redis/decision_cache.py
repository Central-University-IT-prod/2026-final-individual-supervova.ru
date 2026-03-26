from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from uuid import UUID

    from redis.asyncio import Redis

_DECISION_KEY_PREFIX = "subject"
_DECISIONS_SET_SUFFIX = "decisions"
_DECISION_TTL_SECONDS = 604800  # 7 days


class RedisDecisionCache:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def add_decision(self, subject_id: UUID, decision_id: UUID) -> None:
        key = self._build_key(subject_id)
        await self._redis.sadd(key, str(decision_id))
        await self._redis.expire(key, _DECISION_TTL_SECONDS)

    async def is_valid_decision(self, subject_id: UUID, decision_id: UUID) -> bool:
        key = self._build_key(subject_id)
        return bool(await self._redis.sismember(key, str(decision_id)))

    @staticmethod
    def _build_key(subject_id: UUID) -> str:
        return f"{_DECISION_KEY_PREFIX}:{subject_id!s}:{_DECISIONS_SET_SUFFIX}"
