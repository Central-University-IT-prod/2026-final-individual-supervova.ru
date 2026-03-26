from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.orm.attributes import set_committed_value

from src.domain.notification.entities import NotificationRule
from src.domain.notification.value_objects import NotificationChannelType, NotificationTrigger
from src.infrastructure.persistence.postgres.models.notification_rule import (
    NotificationRuleEnvironmentFilterModel,
    NotificationRuleMetricFilterModel,
    NotificationRuleModel,
    NotificationRuleSeverityFilterModel,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


def _model_to_entity(m: NotificationRuleModel) -> NotificationRule:
    return NotificationRule(
        id=m.id,
        name=m.name,
        triggers=[NotificationTrigger(t) for t in m.triggers],
        channel_type=NotificationChannelType(m.channel_type),
        recipient=m.recipient,
        experiment_id=m.experiment_id,
        rate_limit_seconds=m.rate_limit_seconds,
        message_template=m.message_template,
        batch_window_seconds=m.batch_window_seconds,
        severity_filter=[sf.severity for sf in m.severity_filters] or None,
        metric_ids_filter=[mf.metric_id for mf in m.metric_filters] or None,
        time_window_start=m.time_window_start,
        time_window_end=m.time_window_end,
        environment_filter=[ef.environment for ef in m.environment_filters] or None,
        is_active=m.is_active,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


def _with_filters_options() -> list:
    return [
        selectinload(NotificationRuleModel.severity_filters),
        selectinload(NotificationRuleModel.metric_filters),
        selectinload(NotificationRuleModel.environment_filters),
    ]


def _sync_filters(model: NotificationRuleModel, rule: NotificationRule) -> None:
    model.severity_filters = [
        NotificationRuleSeverityFilterModel(rule_id=model.id, severity=s)
        for s in (rule.severity_filter or [])
    ]
    model.metric_filters = [
        NotificationRuleMetricFilterModel(rule_id=model.id, metric_id=mid)
        for mid in (rule.metric_ids_filter or [])
    ]
    model.environment_filters = [
        NotificationRuleEnvironmentFilterModel(rule_id=model.id, environment=e)
        for e in (rule.environment_filter or [])
    ]


def _apply_scalars(model: NotificationRuleModel, rule: NotificationRule) -> None:
    model.name = rule.name
    model.triggers = [t.value for t in rule.triggers]
    model.channel_type = rule.channel_type.value
    model.recipient = rule.recipient
    model.experiment_id = rule.experiment_id
    model.rate_limit_seconds = rule.rate_limit_seconds
    model.message_template = rule.message_template
    model.batch_window_seconds = rule.batch_window_seconds
    model.time_window_start = rule.time_window_start
    model.time_window_end = rule.time_window_end
    model.is_active = rule.is_active
    model.updated_at = rule.updated_at


class SqlAlchemyNotificationRuleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _init_filter_collections(model: NotificationRuleModel) -> None:
        set_committed_value(model, "severity_filters", [])
        set_committed_value(model, "metric_filters", [])
        set_committed_value(model, "environment_filters", [])

    async def save(self, rule: NotificationRule) -> NotificationRule:
        if rule.id is None:
            model = NotificationRuleModel(
                created_at=rule.created_at,
                updated_at=rule.updated_at,
            )
            _apply_scalars(model, rule)
            self._session.add(model)
            await self._session.flush()
            self._init_filter_collections(model)
            _sync_filters(model, rule)
            await self._session.commit()
            return _model_to_entity(model)

        existing = await self._session.scalar(
            select(NotificationRuleModel)
            .where(NotificationRuleModel.id == rule.id)
            .options(*_with_filters_options()),
        )
        if existing is None:
            model = NotificationRuleModel(id=rule.id, created_at=rule.created_at, updated_at=rule.updated_at)
            _apply_scalars(model, rule)
            self._session.add(model)
            await self._session.flush()
            self._init_filter_collections(model)
            _sync_filters(model, rule)
            await self._session.commit()
            return _model_to_entity(model)

        _apply_scalars(existing, rule)
        _sync_filters(existing, rule)
        await self._session.commit()
        return _model_to_entity(existing)

    async def get_by_id(self, rule_id: uuid.UUID) -> NotificationRule | None:
        result = await self._session.scalar(
            select(NotificationRuleModel)
            .where(NotificationRuleModel.id == rule_id)
            .options(*_with_filters_options()),
        )
        return _model_to_entity(result) if result else None

    async def list_active_by_trigger(
        self,
        trigger: NotificationTrigger,
        experiment_id: uuid.UUID | None,
    ) -> list[NotificationRule]:
        stmt = (
            select(NotificationRuleModel)
            .where(
                NotificationRuleModel.is_active.is_(True),
                NotificationRuleModel.triggers.contains([trigger.value]),
            )
            .options(*_with_filters_options())
        )
        if experiment_id is not None:
            stmt = stmt.where(
                (NotificationRuleModel.experiment_id == experiment_id)
                | NotificationRuleModel.experiment_id.is_(None),
            )
        else:
            stmt = stmt.where(NotificationRuleModel.experiment_id.is_(None))
        result = await self._session.scalars(stmt)
        return [_model_to_entity(m) for m in result.all()]

    async def list_all(self) -> list[NotificationRule]:
        result = await self._session.scalars(
            select(NotificationRuleModel).options(*_with_filters_options()),
        )
        return [_model_to_entity(m) for m in result.all()]

    async def delete(self, rule_id: uuid.UUID) -> None:
        model = await self._session.scalar(
            select(NotificationRuleModel).where(NotificationRuleModel.id == rule_id),
        )
        if model:
            await self._session.delete(model)
            await self._session.commit()
