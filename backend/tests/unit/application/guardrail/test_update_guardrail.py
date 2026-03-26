from decimal import Decimal

import pytest

from src.application.commands.guardrail.update_guardrail.dto import UpdateGuardrailInput
from src.application.commands.guardrail.update_guardrail.handler import UpdateGuardrailUsecase
from src.domain.guardrail.exceptions import GuardrailNotFoundError, InvalidGuardrailDataError
from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from tests.unit.application.fixtures import (
    make_guardrail,
    make_user_id,
    mock_uow_with_guardrails,
)

pytestmark = pytest.mark.asyncio


async def test_update_guardrail_threshold_success() -> None:
    guardrail = make_guardrail(threshold=Decimal("0.05"))
    uow = mock_uow_with_guardrails()
    uow.guardrails.get_by_id.return_value = guardrail
    uow.guardrails.save.side_effect = lambda g: g

    usecase = UpdateGuardrailUsecase(uow=uow)
    dto = UpdateGuardrailInput(
        guardrail_id=guardrail.id.value,
        threshold=Decimal("0.1"),
    )

    result = await usecase.execute(make_user_id(), dto)

    assert result.threshold == Decimal("0.1")


async def test_update_guardrail_action_success() -> None:
    guardrail = make_guardrail(action=GuardrailAction.PAUSE)
    uow = mock_uow_with_guardrails()
    uow.guardrails.get_by_id.return_value = guardrail
    uow.guardrails.save.side_effect = lambda g: g

    usecase = UpdateGuardrailUsecase(uow=uow)
    dto = UpdateGuardrailInput(
        guardrail_id=guardrail.id.value,
        action=GuardrailAction.ROLLBACK_TO_CONTROL,
    )

    result = await usecase.execute(make_user_id(), dto)

    assert result.action == GuardrailAction.ROLLBACK_TO_CONTROL


async def test_update_guardrail_observation_window_success() -> None:
    guardrail = make_guardrail(observation_window_seconds=600)
    uow = mock_uow_with_guardrails()
    uow.guardrails.get_by_id.return_value = guardrail
    uow.guardrails.save.side_effect = lambda g: g

    usecase = UpdateGuardrailUsecase(uow=uow)
    dto = UpdateGuardrailInput(
        guardrail_id=guardrail.id.value,
        observation_window_seconds=1800,
    )

    result = await usecase.execute(make_user_id(), dto)

    assert result.observation_window_seconds == 1800


async def test_update_guardrail_no_fields_is_noop() -> None:
    guardrail = make_guardrail(threshold=Decimal("0.05"), action=GuardrailAction.PAUSE)
    uow = mock_uow_with_guardrails()
    uow.guardrails.get_by_id.return_value = guardrail
    uow.guardrails.save.side_effect = lambda g: g

    usecase = UpdateGuardrailUsecase(uow=uow)
    dto = UpdateGuardrailInput(guardrail_id=guardrail.id.value)

    result = await usecase.execute(make_user_id(), dto)

    assert result.threshold == Decimal("0.05")
    assert result.action == GuardrailAction.PAUSE


async def test_update_guardrail_not_found_raises() -> None:
    uow = mock_uow_with_guardrails()
    uow.guardrails.get_by_id.return_value = None

    usecase = UpdateGuardrailUsecase(uow=uow)
    from uuid6 import uuid7

    dto = UpdateGuardrailInput(guardrail_id=uuid7(), threshold=Decimal("0.1"))

    with pytest.raises(GuardrailNotFoundError):
        await usecase.execute(make_user_id(), dto)


async def test_update_guardrail_zero_threshold_raises() -> None:
    guardrail = make_guardrail()
    uow = mock_uow_with_guardrails()
    uow.guardrails.get_by_id.return_value = guardrail

    usecase = UpdateGuardrailUsecase(uow=uow)
    dto = UpdateGuardrailInput(guardrail_id=guardrail.id.value, threshold=Decimal(0))

    with pytest.raises(InvalidGuardrailDataError):
        await usecase.execute(make_user_id(), dto)
