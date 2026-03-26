from datetime import UTC
from unittest.mock import AsyncMock

import pytest
from dirty_equals import IsNow
from uuid6 import uuid7

from src.application.commands.feature_flag.update_feature_flag.dto import (
    UpdateFeatureFlagInput,
    UpdateFeatureFlagOutput,
)
from src.application.commands.feature_flag.update_feature_flag.handler import (
    UpdateFeatureFlagUsecase,
)
from src.domain.common.value_objects.unset import UNSET
from src.domain.feature_flag.exceptions import (
    FeatureFlagNotFoundError,
    InvalidFeatureFlagDataError,
)
from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from tests.unit.application.fixtures import (
    make_admin_user,
    make_feature_flag,
    mock_uow_with_feature_flags,
)

pytestmark = pytest.mark.asyncio


class TestUpdateFeatureFlagUsecase:
    async def test_success_update_default_value(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_feature_flags()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        flag = make_feature_flag(
            value_type=FlagValueType.STRING,
            default_value="old",
        )
        uow.feature_flags.get_by_id = AsyncMock(return_value=flag)
        uow.feature_flags.save = AsyncMock(return_value=flag)

        usecase = UpdateFeatureFlagUsecase(uow=uow)
        dto = UpdateFeatureFlagInput(default_value="new_value")
        result = await usecase.execute(admin.id, flag_id=flag.id.value, dto=dto)

        assert isinstance(result, UpdateFeatureFlagOutput)
        assert result.key == "test_flag"
        assert result.default_value == "new_value"
        assert result.value_type == FlagValueType.STRING
        assert result.updated_at == IsNow(tz=UTC)
        uow.feature_flags.get_by_id.assert_called_once_with(flag.id)
        uow.feature_flags.save.assert_called_once()
        uow.commit.assert_called_once()
        assert flag.default_value == "new_value"

    async def test_success_update_metadata(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_feature_flags()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        flag = make_feature_flag(metadata=None)
        uow.feature_flags.get_by_id = AsyncMock(return_value=flag)
        uow.feature_flags.save = AsyncMock(return_value=flag)

        usecase = UpdateFeatureFlagUsecase(uow=uow)
        dto = UpdateFeatureFlagInput(metadata={"team": "backend"})
        result = await usecase.execute(admin.id, flag_id=flag.id.value, dto=dto)

        assert result.metadata == {"team": "backend"}
        assert flag.metadata == {"team": "backend"}
        assert result.updated_at == IsNow(tz=UTC)

    async def test_success_update_description(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_feature_flags()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        flag = make_feature_flag(description="Old desc")
        uow.feature_flags.get_by_id = AsyncMock(return_value=flag)
        uow.feature_flags.save = AsyncMock(return_value=flag)

        usecase = UpdateFeatureFlagUsecase(uow=uow)
        dto = UpdateFeatureFlagInput(description="New desc")
        result = await usecase.execute(admin.id, flag_id=flag.id.value, dto=dto)

        assert result.description == "New desc"
        assert flag.description == "New desc"

    async def test_success_unset_all_fields(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_feature_flags()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        flag = make_feature_flag(
            value_type=FlagValueType.STRING,
            default_value="keep",
            description="keep desc",
            metadata={"keep": "this"},
        )
        uow.feature_flags.get_by_id = AsyncMock(return_value=flag)
        uow.feature_flags.save = AsyncMock(return_value=flag)

        usecase = UpdateFeatureFlagUsecase(uow=uow)
        dto = UpdateFeatureFlagInput(
            default_value=UNSET,
            description=UNSET,
            metadata=UNSET,
        )
        result = await usecase.execute(admin.id, flag_id=flag.id.value, dto=dto)

        assert result.default_value == "keep"
        assert result.description == "keep desc"
        assert result.metadata == {"keep": "this"}
        uow.feature_flags.save.assert_called_once()

    async def test_flag_not_found_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_feature_flags()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        uow.feature_flags.get_by_id = AsyncMock(return_value=None)

        usecase = UpdateFeatureFlagUsecase(uow=uow)
        dto = UpdateFeatureFlagInput(default_value="x")

        with pytest.raises(
            FeatureFlagNotFoundError,
            match="Feature flag with id",
        ):
            await usecase.execute(admin.id, flag_id=uuid7(), dto=dto)

        uow.feature_flags.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_invalid_default_value_type_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_feature_flags()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        flag = make_feature_flag(
            value_type=FlagValueType.INTEGER,
            default_value=42,
        )
        uow.feature_flags.get_by_id = AsyncMock(return_value=flag)

        usecase = UpdateFeatureFlagUsecase(uow=uow)
        dto = UpdateFeatureFlagInput(default_value="not_an_int")

        with pytest.raises(InvalidFeatureFlagDataError, match="Invalid value type"):
            await usecase.execute(admin.id, flag_id=flag.id.value, dto=dto)

        uow.feature_flags.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_no_permission_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_feature_flags()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        uow.users.ensure_permission = AsyncMock(side_effect=NotEnoughPermissionError("no permission"))

        usecase = UpdateFeatureFlagUsecase(uow=uow)
        dto = UpdateFeatureFlagInput(default_value="x")

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(admin.id, flag_id=uuid7(), dto=dto)

        uow.feature_flags.get_by_id.assert_not_called()
        uow.feature_flags.save.assert_not_called()
        uow.commit.assert_not_called()
