from datetime import UTC
from unittest.mock import AsyncMock

import pytest
from dirty_equals import IsNow
from uuid6 import uuid7

from src.application.commands.feature_flag.create_feature_flag.dto import (
    CreateFeatureFlagInput,
    CreateFeatureFlagOutput,
)
from src.application.commands.feature_flag.create_feature_flag.handler import (
    CreateFeatureFlagUsecase,
)
from src.domain.feature_flag.exceptions import (
    InvalidFeatureFlagDataError,
    OwnerIsInactiveError,
)
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
from src.domain.user.exceptions import InactiveUserError
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.unit.application.fixtures import (
    make_admin_user,
    mock_uow_with_feature_flags,
    mock_user_active_checker_on_uow,
)

pytestmark = pytest.mark.asyncio


class TestCreateFeatureFlagUsecase:
    async def test_success(self) -> None:
        admin = make_admin_user()
        owner_id = uuid7()
        uow = mock_uow_with_feature_flags()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        def save_assign_id(flag: object) -> object:
            flag.id = FeatureFlagId(uuid7())
            return flag

        uow.feature_flags.save = AsyncMock(side_effect=save_assign_id)
        mock_user_active_checker_on_uow(uow, ok=True)

        usecase = CreateFeatureFlagUsecase(uow=uow)
        dto = CreateFeatureFlagInput(
            key="new_flag",
            value_type=FlagValueType.BOOLEAN,
            default_value=True,
            owner_id=owner_id,
            description="New flag",
            metadata={"env": "prod"},
        )

        result = await usecase.execute(admin.id, dto)

        assert isinstance(result, CreateFeatureFlagOutput)
        assert result.key == "new_flag"
        assert result.value_type == FlagValueType.BOOLEAN
        assert result.default_value is True
        assert result.description == "New flag"
        assert result.owner_id == owner_id
        assert result.metadata == {"env": "prod"}
        assert result.created_at == IsNow(tz=UTC)
        assert result.updated_at == IsNow(tz=UTC)
        uow.feature_flags.save.assert_called_once()
        uow.commit.assert_called_once()
        uow.users.check_active.assert_awaited_once()

    async def test_owner_not_found_raises(self) -> None:
        admin = make_admin_user()
        missing_owner_id = UserId(uuid7())
        uow = mock_uow_with_feature_flags()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        mock_user_active_checker_on_uow(
            uow,
            ok=False,
            not_found_ids=(missing_owner_id,),
        )

        usecase = CreateFeatureFlagUsecase(uow=uow)
        dto = CreateFeatureFlagInput(
            key="new_flag",
            value_type=FlagValueType.STRING,
            default_value="val",
            owner_id=missing_owner_id.value,
        )

        with pytest.raises(OwnerIsInactiveError, match="Owner user"):
            await usecase.execute(admin.id, dto)

        uow.feature_flags.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_owner_not_active_raises(self) -> None:
        admin = make_admin_user()
        inactive_owner_id = UserId(uuid7())
        uow = mock_uow_with_feature_flags()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        mock_user_active_checker_on_uow(
            uow,
            ok=False,
            inactive_ids=(inactive_owner_id,),
        )

        usecase = CreateFeatureFlagUsecase(uow=uow)
        dto = CreateFeatureFlagInput(
            key="new_flag",
            value_type=FlagValueType.STRING,
            default_value="val",
            owner_id=inactive_owner_id.value,
        )

        with pytest.raises(OwnerIsInactiveError, match="Owner user"):
            await usecase.execute(admin.id, dto)

        uow.feature_flags.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_invalid_key_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_feature_flags()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        mock_user_active_checker_on_uow(uow, ok=True)

        usecase = CreateFeatureFlagUsecase(uow=uow)
        dto = CreateFeatureFlagInput(
            key="X",
            value_type=FlagValueType.STRING,
            default_value="x",
            owner_id=admin.id.value,
        )
        with pytest.raises(InvalidFeatureFlagDataError, match="Flag key"):
            await usecase.execute(admin.id, dto)
        uow.feature_flags.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_invalid_default_value_type_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_feature_flags()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        mock_user_active_checker_on_uow(uow, ok=True)

        usecase = CreateFeatureFlagUsecase(uow=uow)
        dto = CreateFeatureFlagInput(
            key="valid_key",
            value_type=FlagValueType.INTEGER,
            default_value="not_an_int",
            owner_id=admin.id.value,
        )
        with pytest.raises(InvalidFeatureFlagDataError, match="Invalid value type"):
            await usecase.execute(admin.id, dto)
        uow.feature_flags.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_no_permission_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_feature_flags()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        uow.users.ensure_permission = AsyncMock(
            side_effect=NotEnoughPermissionError("no permission"),
        )
        mock_user_active_checker_on_uow(uow, ok=True)

        usecase = CreateFeatureFlagUsecase(uow=uow)
        dto = CreateFeatureFlagInput(
            key="new_flag",
            value_type=FlagValueType.BOOLEAN,
            default_value=True,
            owner_id=admin.id.value,
        )
        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(admin.id, dto)
        uow.feature_flags.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_inactive_user_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_feature_flags()
        uow.users.ensure_permission = AsyncMock(
            side_effect=InactiveUserError("User is inactive"),
        )

        usecase = CreateFeatureFlagUsecase(uow=uow)
        dto = CreateFeatureFlagInput(
            key="new_flag",
            value_type=FlagValueType.BOOLEAN,
            default_value=True,
            owner_id=admin.id.value,
        )
        with pytest.raises(InactiveUserError):
            await usecase.execute(admin.id, dto)
        uow.feature_flags.save.assert_not_called()
        uow.commit.assert_not_called()
