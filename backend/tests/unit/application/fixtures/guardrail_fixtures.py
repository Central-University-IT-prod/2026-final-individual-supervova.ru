from datetime import timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

from uuid6 import uuid7

from src.domain.guardrail.entities.guardrail import Guardrail
from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
from src.domain.guardrail.value_objects.observation_window import ObservationWindow
from src.domain.metric.value_objects.metric_id import MetricId
from tests.unit.application.fixtures.user_fixtures import mock_uow


def make_guardrail(
    *,
    guardrail_id: GuardrailId | None = None,
    metric_id: MetricId | None = None,
    threshold: Decimal = Decimal("0.05"),
    observation_window_seconds: int = 600,
    action: GuardrailAction = GuardrailAction.PAUSE,
) -> Guardrail:
    return Guardrail(
        id=guardrail_id or GuardrailId(uuid7()),
        metric_id=metric_id or MetricId(uuid7()),
        threshold=threshold,
        observation_window=ObservationWindow(window=timedelta(seconds=observation_window_seconds)),
        action=action,
    )


def mock_uow_with_guardrails(uow: MagicMock | None = None) -> MagicMock:
    if uow is None:
        uow = mock_uow()
    uow.guardrails = MagicMock()
    uow.guardrails.save = AsyncMock(side_effect=lambda g: g)
    uow.guardrails.get_by_id = AsyncMock(return_value=None)
    uow.guardrails.get_by_ids = AsyncMock(return_value=[])
    uow.guardrails.get_active_by_ids = AsyncMock(return_value=[])

    uow.metrics = MagicMock()
    uow.metrics.ensure_exists = AsyncMock(return_value=None)
    return uow
