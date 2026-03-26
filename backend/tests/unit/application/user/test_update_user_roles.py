from unittest.mock import AsyncMock

import pytest

from src.application.commands.user.update_user_roles.dto import (
    UpdateUserRolesInput,
    UpdateUserRolesOutput,
)
from src.application.commands.user.update_user_roles.handler import (
    UpdateUserRolesUsecase,
)
from src.domain.common.value_objects.unset import UNSET
from src.domain.user.exceptions import InactiveUserError, InvalidUserDataError
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.exceptions.user import UserNotFoundError
from src.domain.user.value_objects.role import UserRole
from tests.unit.application.fixtures import (
    make_admin_user,
    make_experimenter_user,
    make_user,
    make_user_id,
    mock_uow,
)

pytestmark = pytest.mark.asyncio


class TestUpdateUserRolesUsecase:
    async def test_update_roles_only_keeps_experimenter_config(self) -> None:
        admin = make_admin_user()
        target = make_experimenter_user()
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id = AsyncMock(return_value=target)
        uow.users.get_roles_by_user_id = AsyncMock(return_value=admin.roles)

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=target.id,
            roles={UserRole.EXPERIMENTER, UserRole.VIEWER},
            default_min_approves=UNSET,
            approver_group_ids=UNSET,
        )

        result = await usecase.execute(admin.id, dto)

        assert isinstance(result, UpdateUserRolesOutput)
        assert set(result.roles) == {UserRole.EXPERIMENTER, UserRole.VIEWER}
        uow.users.validate_group.assert_not_called()
        uow.users.save.assert_called_once()
        uow.commit.assert_called_once()

    async def test_update_roles_with_new_experimenter_requires_config(
        self,
    ) -> None:
        admin = make_admin_user()
        target = make_user(roles={UserRole.VIEWER})
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id = AsyncMock(return_value=target)
        uow.users.get_roles_by_user_id = AsyncMock(return_value=admin.roles)

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=target.id,
            roles={UserRole.EXPERIMENTER},
            default_min_approves=UNSET,
            approver_group_ids=UNSET,
        )

        with pytest.raises(InvalidUserDataError, match="must be provided"):
            await usecase.execute(admin.id, dto)

        uow.users.save.assert_not_called()

    async def test_update_roles_with_new_experimenter_applies_config(
        self,
    ) -> None:
        admin = make_admin_user()
        target = make_user(roles={UserRole.VIEWER})
        approver_id = make_user_id()
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id = AsyncMock(return_value=target)
        uow.users.get_roles_by_user_id = AsyncMock(return_value=admin.roles)

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=target.id,
            roles={UserRole.EXPERIMENTER},
            default_min_approves=1,
            approver_group_ids={approver_id},
        )

        result = await usecase.execute(admin.id, dto)

        assert set(result.roles) == {UserRole.EXPERIMENTER}
        uow.users.validate_group.assert_awaited_once()
        uow.users.save.assert_called_once()

    async def test_update_roles_removing_experimenter_clears_config(self) -> None:
        admin = make_admin_user()
        target = make_experimenter_user()
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id = AsyncMock(return_value=target)
        uow.users.get_roles_by_user_id = AsyncMock(return_value=admin.roles)

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=target.id,
            roles={UserRole.VIEWER},
            default_min_approves=UNSET,
            approver_group_ids=UNSET,
        )

        result = await usecase.execute(admin.id, dto)

        assert set(result.roles) == {UserRole.VIEWER}
        assert result.default_min_approves is None
        assert result.approver_group_ids == ()
        saved = uow.users.save.call_args[0][0]
        assert not saved.approver_group_ids
        assert saved.default_min_approves is None

    async def test_update_roles_removing_experimenter_with_config_passed_raises(
        self,
    ) -> None:
        admin = make_admin_user()
        target = make_experimenter_user()
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id = AsyncMock(return_value=target)
        uow.users.get_roles_by_user_id = AsyncMock(return_value=admin.roles)

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=target.id,
            roles={UserRole.VIEWER},
            default_min_approves=1,
            approver_group_ids={make_user_id()},
        )

        with pytest.raises(InvalidUserDataError, match="must not be provided"):
            await usecase.execute(admin.id, dto)

        uow.users.save.assert_not_called()

    async def test_update_experimenter_config_only_success(self) -> None:
        admin = make_admin_user()
        target = make_experimenter_user()
        new_approver_id = make_user_id()
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id = AsyncMock(return_value=target)
        uow.users.get_roles_by_user_id = AsyncMock(return_value=admin.roles)

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=target.id,
            roles=UNSET,
            default_min_approves=2,
            approver_group_ids={new_approver_id, make_user_id()},
        )

        result = await usecase.execute(admin.id, dto)

        assert set(result.roles) == {UserRole.EXPERIMENTER}
        uow.users.validate_group.assert_awaited_once()
        call_args = uow.users.validate_group.call_args[0]
        assert len(call_args[0]) == 2
        assert new_approver_id in call_args[0]

    async def test_update_experimenter_config_only_non_experimenter_raises(
        self,
    ) -> None:
        admin = make_admin_user()
        target = make_user(roles={UserRole.VIEWER})
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id = AsyncMock(return_value=target)
        uow.users.get_roles_by_user_id = AsyncMock(return_value=admin.roles)

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=target.id,
            roles=UNSET,
            default_min_approves=1,
            approver_group_ids={make_user_id()},
        )

        with pytest.raises(InvalidUserDataError, match="without experimenter"):
            await usecase.execute(admin.id, dto)

        uow.users.save.assert_not_called()

    async def test_empty_roles_raises(self) -> None:
        admin = make_admin_user()
        target = make_user()
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id = AsyncMock(return_value=target)
        uow.users.get_roles_by_user_id = AsyncMock(return_value=admin.roles)

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=target.id,
            roles=set(),
            default_min_approves=UNSET,
            approver_group_ids=UNSET,
        )

        with pytest.raises(InvalidUserDataError, match="at least one role"):
            await usecase.execute(admin.id, dto)

        uow.users.save.assert_not_called()

    async def test_target_not_found_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow()
        uow.users.get_by_id = AsyncMock(return_value=None)
        uow.users.get_roles_by_user_id = AsyncMock(return_value=admin.roles)

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=make_user_id(),
            roles={UserRole.VIEWER},
            default_min_approves=UNSET,
            approver_group_ids=UNSET,
        )

        with pytest.raises(UserNotFoundError):
            await usecase.execute(admin.id, dto)

        uow.users.save.assert_not_called()

    async def test_inactive_approver_in_group_raises(self) -> None:
        admin = make_admin_user()
        target = make_user(roles={UserRole.VIEWER})
        inactive_approver_id = make_user_id()
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id = AsyncMock(return_value=target)
        uow.users.get_roles_by_user_id = AsyncMock(return_value=admin.roles)
        uow.users.validate_group = AsyncMock(
            side_effect=InactiveUserError(
                "Approvers are inactive",
                inactive_values=[inactive_approver_id.value],
            ),
        )

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=target.id,
            roles={UserRole.EXPERIMENTER},
            default_min_approves=1,
            approver_group_ids={inactive_approver_id},
        )

        with pytest.raises(InactiveUserError) as exc_info:
            await usecase.execute(admin.id, dto)

        assert inactive_approver_id.value in exc_info.value.inactive_values
        uow.users.save.assert_not_called()

    async def test_initiator_no_permission_raises(self) -> None:
        viewer = make_user(roles={UserRole.VIEWER})
        target = make_user()
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id = AsyncMock(return_value=viewer)
        uow.users.get_roles_by_user_id = AsyncMock(return_value=viewer.roles)
        uow.users.ensure_permission = AsyncMock(
            side_effect=NotEnoughPermissionError("does not have permission")
        )

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=target.id,
            roles={UserRole.VIEWER},
            default_min_approves=UNSET,
            approver_group_ids=UNSET,
        )

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(viewer.id, dto)

        uow.users.save.assert_not_called()
