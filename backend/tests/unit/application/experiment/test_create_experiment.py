from decimal import Decimal
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.application.commands.experiment.create_experiment.dto import (
    CreateExperimentInput,
    VariantInput,
)
from src.application.commands.experiment.create_experiment.handler import CreateExperimentUsecase
from src.domain.common.exceptions import IsArchivedError
from src.domain.experiment.exceptions import ExperimentAlreadyExistsForFlagError, InvalidExperimentDataError
from src.domain.feature_flag.exceptions import FeatureFlagNotFoundError
from src.domain.user.exceptions import InactiveUserError
from tests.unit.application.fixtures import (
    make_user_id,
    mock_feature_flag_on_uow,
    mock_uow_with_experiments,
)

pytestmark = pytest.mark.asyncio

_VARIANTS = [
    VariantInput(name="control", value="off", weight=Decimal("0.5"), is_control=True),
    VariantInput(name="treatment", value="on", weight=Decimal("0.5"), is_control=False),
]


def _make_dto(**overrides: Any) -> CreateExperimentInput:
    defaults: dict[str, Any] = {
        "flag_key": "test_flag",
        "name": "My Experiment",
        "audience_share": Decimal("1.0"),
        "variants": _VARIANTS,
    }
    return CreateExperimentInput(**{**defaults, **overrides})


def _make_usecase(
    *,
    uow: MagicMock | None = None,
    flag_key: str = "test_flag",
) -> tuple[CreateExperimentUsecase, MagicMock]:
    uow = uow or mock_uow_with_experiments()
    mock_feature_flag_on_uow(uow, flag_key=flag_key)
    return CreateExperimentUsecase(uow=uow), uow


class TestCreateExperimentSuccess:
    async def test_returns_rich_detail_output(self) -> None:
        usecase, uow = _make_usecase()

        result = await usecase.execute(make_user_id(), _make_dto())

        assert result.experiment_id is not None
        assert result.revision_id is not None
        assert result.name == "My Experiment"
        assert result.status.value == "draft"
        assert result.config_version == 1
        assert result.audience_share == Decimal("1.0")
        assert len(result.variants) == 2
        assert result.variants[0].name == "control"
        assert result.reviews == []
        assert result.completion_decision is None
        uow.experiments.save.assert_awaited_once()
        uow.experiment_revisions.save.assert_awaited_once()
        uow.commit.assert_awaited_once()


class TestCreateExperimentFailures:
    async def test_flag_not_found_raises(self) -> None:
        uow = mock_uow_with_experiments()
        uow.feature_flags.get_by_key = AsyncMock(return_value=None)
        usecase = CreateExperimentUsecase(uow=uow)

        with pytest.raises(FeatureFlagNotFoundError):
            await usecase.execute(make_user_id(), _make_dto())

    async def test_flag_has_active_experiment_raises(self) -> None:
        from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus

        uow = mock_uow_with_experiments()
        mock_feature_flag_on_uow(uow)
        uow.experiment_revisions.get_active_status_by_feature_flag_id = AsyncMock(
            return_value=ExperimentStatus.RUNNING,
        )
        usecase = CreateExperimentUsecase(uow=uow)

        with pytest.raises(ExperimentAlreadyExistsForFlagError):
            await usecase.execute(make_user_id(), _make_dto())

    async def test_invalid_audience_share_raises(self) -> None:
        usecase, _ = _make_usecase()
        dto = _make_dto(
            audience_share=Decimal("0.5"),
            variants=[VariantInput(name="control", value="off", weight=Decimal("1.0"), is_control=True)],
        )

        with pytest.raises(InvalidExperimentDataError):
            await usecase.execute(make_user_id(), dto)

    async def test_no_control_variant_raises(self) -> None:
        usecase, _ = _make_usecase()
        dto = _make_dto(
            variants=[
                VariantInput(name="a", value="a", weight=Decimal("0.5"), is_control=False),
                VariantInput(name="b", value="b", weight=Decimal("0.5"), is_control=False),
            ]
        )

        with pytest.raises(InvalidExperimentDataError):
            await usecase.execute(make_user_id(), dto)

    async def test_inactive_user_raises(self) -> None:
        uow = mock_uow_with_experiments()
        uow.users.ensure_permission = AsyncMock(
            side_effect=InactiveUserError("User is inactive"),
        )
        usecase = CreateExperimentUsecase(uow=uow)

        with pytest.raises(InactiveUserError):
            await usecase.execute(make_user_id(), _make_dto())

        uow.experiments.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_archived_flag_raises_with_value(self) -> None:
        uow = mock_uow_with_experiments()
        flag = mock_feature_flag_on_uow(uow)
        flag.is_archived = True
        usecase = CreateExperimentUsecase(uow=uow)

        with pytest.raises(IsArchivedError) as exc_info:
            await usecase.execute(make_user_id(), _make_dto())

        assert "test_flag" in exc_info.value.archived_values
        uow.experiments.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_archived_guardrail_raises_with_values(self) -> None:
        from uuid import uuid4

        guardrail_id = uuid4()
        uow = mock_uow_with_experiments()
        mock_feature_flag_on_uow(uow)
        uow.guardrails.ensure_active = AsyncMock(
            side_effect=IsArchivedError("Guardrails are archived", archived_values=[guardrail_id]),
        )
        usecase = CreateExperimentUsecase(uow=uow)
        dto = _make_dto(guardrail_ids=[guardrail_id])

        with pytest.raises(IsArchivedError) as exc_info:
            await usecase.execute(make_user_id(), dto)

        assert guardrail_id in exc_info.value.archived_values
        uow.experiments.save.assert_not_called()
        uow.commit.assert_not_called()
