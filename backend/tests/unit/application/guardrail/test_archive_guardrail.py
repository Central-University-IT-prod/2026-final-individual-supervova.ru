import pytest
from uuid6 import uuid7

from src.application.commands.guardrail.archive_guardrail.dto import ArchiveGuardrailInput
from src.application.commands.guardrail.archive_guardrail.handler import ArchiveGuardrailUsecase
from src.domain.guardrail.exceptions import GuardrailNotFoundError
from tests.unit.application.fixtures import (
    make_guardrail,
    make_user_id,
    mock_uow_with_guardrails,
)

pytestmark = pytest.mark.asyncio

class TestGuardrails:
    async def test_archive_guardrail_success(self) -> None:
        guardrail = make_guardrail()
        uow = mock_uow_with_guardrails()
        uow.guardrails.get_by_id.return_value = guardrail

        usecase = ArchiveGuardrailUsecase(uow=uow)
        dto = ArchiveGuardrailInput(guardrail_id=guardrail.id.value)

        await usecase.execute(make_user_id(), dto)

        assert guardrail.is_archived is True
        uow.guardrails.save.assert_awaited_once()


    async def test_archive_guardrail_not_found_raises(self) -> None:
        uow = mock_uow_with_guardrails()
        uow.guardrails.get_by_id.return_value = None

        usecase = ArchiveGuardrailUsecase(uow=uow)
        dto = ArchiveGuardrailInput(guardrail_id=uuid7())

        with pytest.raises(GuardrailNotFoundError):
            await usecase.execute(make_user_id(), dto)


    async def test_archive_already_archived_raises(self) -> None:
        guardrail = make_guardrail()
        guardrail.is_archived = True
        uow = mock_uow_with_guardrails()
        uow.guardrails.get_by_id.return_value = guardrail

        usecase = ArchiveGuardrailUsecase(uow=uow)
        dto = ArchiveGuardrailInput(guardrail_id=guardrail.id.value)

        with pytest.raises(GuardrailNotFoundError):
            await usecase.execute(make_user_id(), dto)
