from decimal import Decimal
from unittest.mock import AsyncMock

import pytest

from src.application.commands.guardrail.create_guardrail.dto import CreateGuardrailInput
from src.application.commands.guardrail.create_guardrail.handler import CreateGuardrailUsecase
from src.domain.guardrail.exceptions import InvalidGuardrailDataError
from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
from src.domain.metric.exceptions import MetricNotFoundError
from tests.unit.application.fixtures import (
    make_metric,
    make_user_id,
    mock_uow_with_guardrails,
)

pytestmark = pytest.mark.asyncio


def _make_uow(*, metric_found: bool = True):
    uow = mock_uow_with_guardrails()
    uow.metrics.ensure_exists = AsyncMock(return_value=None)
    if not metric_found:
        uow.metrics.ensure_exists = AsyncMock(side_effect=MetricNotFoundError("not found"))
    return uow


def _make_usecase(*, metric_found: bool = True, uow=None):
    return CreateGuardrailUsecase(
        uow=uow or _make_uow(metric_found=metric_found),
    )


async def test_create_guardrail_success() -> None:
    from uuid6 import uuid7

    uow = _make_uow()
    metric = make_metric()

    async def save_and_assign_id(guardrail):
        guardrail.id = GuardrailId(uuid7())
        return guardrail

    uow.guardrails.save.side_effect = save_and_assign_id

    usecase = CreateGuardrailUsecase(uow=uow)
    dto = CreateGuardrailInput(
        metric_id=metric.id.value,
        threshold=Decimal("0.05"),
        observation_window_seconds=600,
        action=GuardrailAction.PAUSE,
    )

    result = await usecase.execute(make_user_id(), dto)

    assert result.threshold == Decimal("0.05")
    assert result.observation_window_seconds == 600
    assert result.action == GuardrailAction.PAUSE
    assert result.metric_id == metric.id.value


async def test_create_guardrail_metric_not_found_raises() -> None:
    usecase = _make_usecase(metric_found=False)
    dto = CreateGuardrailInput(
        metric_id=make_metric().id.value,
        threshold=Decimal("0.1"),
        observation_window_seconds=300,
        action=GuardrailAction.PAUSE,
    )

    with pytest.raises(MetricNotFoundError):
        await usecase.execute(make_user_id(), dto)


async def test_create_guardrail_zero_threshold_raises() -> None:
    usecase = _make_usecase()
    metric = make_metric()
    dto = CreateGuardrailInput(
        metric_id=metric.id.value,
        threshold=Decimal(0),
        observation_window_seconds=600,
        action=GuardrailAction.PAUSE,
    )

    with pytest.raises(InvalidGuardrailDataError):
        await usecase.execute(make_user_id(), dto)


async def test_create_guardrail_negative_threshold_raises() -> None:
    usecase = _make_usecase()
    metric = make_metric()
    dto = CreateGuardrailInput(
        metric_id=metric.id.value,
        threshold=Decimal(-1),
        observation_window_seconds=600,
        action=GuardrailAction.ROLLBACK_TO_CONTROL,
    )

    with pytest.raises(InvalidGuardrailDataError):
        await usecase.execute(make_user_id(), dto)


async def test_create_guardrail_zero_observation_window_raises() -> None:
    usecase = _make_usecase()
    metric = make_metric()
    dto = CreateGuardrailInput(
        metric_id=metric.id.value,
        threshold=Decimal("0.1"),
        observation_window_seconds=0,
        action=GuardrailAction.PAUSE,
    )

    with pytest.raises(InvalidGuardrailDataError):
        await usecase.execute(make_user_id(), dto)
