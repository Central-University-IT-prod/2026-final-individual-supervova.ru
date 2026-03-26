from __future__ import annotations

import json
import logging
import time as time_module
import uuid
from datetime import UTC, datetime

from redis.asyncio import Redis

from src.application.ports.notification_sender import NotificationMessage, NotificationSender
from src.domain.notification.entities import NotificationRule
from src.domain.notification.repository import NotificationRuleRepository
from src.domain.notification.value_objects import (
    TRIGGER_SEVERITY_MAP,
    NotificationChannelType,
    NotificationTrigger,
)

logger = logging.getLogger(__name__)

_BATCH_KEY_PREFIX = "notif_batch:"

_BATCH_FLUSH_AT_PREFIX = "notif_batch_flush_at:"
_DEDUP_KEY_PREFIX = "notif_dedup:"


class NotificationDispatcherImpl:
    def __init__(
        self,
        repo: NotificationRuleRepository,
        redis: Redis,
        senders: dict[NotificationChannelType, NotificationSender],
        environment: str,
    ) -> None:
        self._repo = repo
        self._redis = redis
        self._senders = senders
        self._environment = environment

    async def notify(
        self,
        trigger: NotificationTrigger,
        message: NotificationMessage,
        experiment_id: uuid.UUID | None = None,
    ) -> None:
        rules = await self._repo.list_active_by_trigger(trigger, experiment_id)
        if not rules:
            return

        severity = TRIGGER_SEVERITY_MAP.get(trigger, message.severity)

        for rule in rules:
            if not self._passes_filters(rule, trigger, message, str(severity)):
                continue

            if rule.batch_window_seconds:
                await self._enqueue_batch(rule, message)
            else:
                await self._send_immediate(rule, message, trigger, experiment_id)

    def _passes_filters(
        self,
        rule: NotificationRule,
        trigger: NotificationTrigger,
        message: NotificationMessage,
        severity_str: str,
    ) -> bool:
        if rule.environment_filter and self._environment not in rule.environment_filter:
            return False
        if rule.severity_filter and severity_str not in rule.severity_filter:
            return False
        if not self._passes_metric_filter(rule, trigger, message):
            return False
        return self._passes_time_window(rule)

    @staticmethod
    def _passes_metric_filter(
        rule: NotificationRule,
        trigger: NotificationTrigger,
        message: NotificationMessage,
    ) -> bool:
        if trigger != NotificationTrigger.GUARDRAIL_TRIGGERED or not rule.metric_ids_filter:
            return True
        metric_id_str = message.extra.get("metric_id")
        if metric_id_str is None:
            return False
        try:
            mid = uuid.UUID(metric_id_str)
        except ValueError:
            return False
        return mid in rule.metric_ids_filter

    @staticmethod
    def _passes_time_window(rule: NotificationRule) -> bool:
        if rule.time_window_start is None or rule.time_window_end is None:
            return True
        now_time = datetime.now(UTC).time().replace(tzinfo=None)
        start = rule.time_window_start
        end = rule.time_window_end
        if start <= end:
            return start <= now_time <= end
        return now_time >= start or now_time <= end

    async def _send_immediate(
        self,
        rule: NotificationRule,
        message: NotificationMessage,
        trigger: NotificationTrigger,
        experiment_id: uuid.UUID | None,
    ) -> None:
        assert rule.id is not None

        if rule.rate_limit_seconds > 0:
            dedup_key = (
                f"{_DEDUP_KEY_PREFIX}{rule.id}:{trigger}:{experiment_id or 'global'}"
            )
            if await self._redis.exists(dedup_key):
                return
            await self._redis.setex(dedup_key, rule.rate_limit_seconds, "1")

        text = message.render(rule.message_template)
        await self._deliver(rule.channel_type, rule.recipient, text)

    async def _enqueue_batch(self, rule: NotificationRule, message: NotificationMessage) -> None:
        assert rule.id is not None

        batch_key = f"{_BATCH_KEY_PREFIX}{rule.id}"
        flush_at_key = f"{_BATCH_FLUSH_AT_PREFIX}{rule.id}"

        payload = json.dumps({
            "recipient": rule.recipient,
            "channel_type": rule.channel_type.value,
            "template": rule.message_template,
            "trigger": message.trigger.value,
            "severity": message.severity.value,
            "experiment_id": message.experiment_id,
            "experiment_name": message.experiment_name,
            "metric_name": message.metric_name,
            "actual_value": message.actual_value,
            "threshold": message.threshold,
            **message.extra,
        })
        await self._redis.rpush(batch_key, payload)

        flush_at_ts = str(time_module.time() + rule.batch_window_seconds)
        await self._redis.setnx(flush_at_key, flush_at_ts)

    async def flush_batches(self) -> None:
        now = time_module.time()
        flush_keys: list[str] = []
        async for key in self._redis.scan_iter(f"{_BATCH_FLUSH_AT_PREFIX}*"):
            flush_at_str = await self._redis.get(key)
            if flush_at_str is not None and float(flush_at_str) <= now:
                flush_keys.append(key)

        for flush_key in flush_keys:
            rule_id_str = flush_key.removeprefix(_BATCH_FLUSH_AT_PREFIX)
            batch_key = f"{_BATCH_KEY_PREFIX}{rule_id_str}"
            await self._flush_one_batch(batch_key, flush_key)

    async def _flush_one_batch(self, batch_key: str, flush_at_key: str) -> None:
        raw_items: list[bytes] = await self._redis.lrange(batch_key, 0, -1)  # type: ignore[misc]
        if not raw_items:
            await self._redis.delete(flush_at_key)
            return

        items = [json.loads(item) for item in raw_items]
        first = items[0]
        recipient: str = first["recipient"]
        channel_type = NotificationChannelType(first["channel_type"])
        template: str | None = first.get("template")

        parts: list[str] = []
        for item in items:
            trigger_val = NotificationTrigger(item["trigger"])
            msg = NotificationMessage(
                trigger=trigger_val,
                severity=TRIGGER_SEVERITY_MAP.get(
                    trigger_val,
                    TRIGGER_SEVERITY_MAP[NotificationTrigger.GUARDRAIL_TRIGGERED],
                ),
                experiment_id=item.get("experiment_id", ""),
                experiment_name=item.get("experiment_name", ""),
                metric_name=item.get("metric_name", ""),
                actual_value=item.get("actual_value", ""),
                threshold=item.get("threshold", ""),
            )
            parts.append(msg.render(template))

        batch_text = "\n---\n".join(parts)
        await self._deliver(channel_type, recipient, batch_text)
        await self._redis.delete(batch_key, flush_at_key)

    async def _deliver(
        self,
        channel_type: NotificationChannelType,
        recipient: str,
        text: str,
    ) -> None:
        sender = self._senders.get(channel_type)
        if sender is None:
            logger.warning("No sender configured for channel %s", channel_type)
            return
        await sender.send(recipient, text)
