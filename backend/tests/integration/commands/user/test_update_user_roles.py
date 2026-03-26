from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from src.application.commands.user.update_user_roles.dto import UpdateUserRolesInput
from src.application.commands.user.update_user_roles.handler import UpdateUserRolesUsecase
from src.domain.user.exceptions import InvalidUserDataError
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import seed_admin, seed_approver, seed_viewer

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestUpdateUserRoles:
    async def test_add_experimenter_role_with_config(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        viewer_id = await seed_viewer(uow)
        approver_id = await seed_approver(uow)

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=UserId(viewer_id),
            roles={UserRole.EXPERIMENTER},
            default_min_approves=1,
            approver_group_ids={UserId(approver_id)},
        )

        result = await usecase.execute(UserId(admin_id), dto)

        assert UserRole.EXPERIMENTER in result.roles
        assert result.default_min_approves == 1

    async def test_remove_experimenter_role_clears_config(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        viewer_id = await seed_viewer(uow)
        approver_id = await seed_approver(uow)

        usecase = UpdateUserRolesUsecase(uow=uow)

        dto_add = UpdateUserRolesInput(
            target_user_id=UserId(viewer_id),
            roles={UserRole.EXPERIMENTER},
            default_min_approves=1,
            approver_group_ids={UserId(approver_id)},
        )
        await usecase.execute(UserId(admin_id), dto_add)

        dto_remove = UpdateUserRolesInput(
            target_user_id=UserId(viewer_id),
            roles={UserRole.VIEWER},
        )
        result = await usecase.execute(UserId(admin_id), dto_remove)

        assert UserRole.EXPERIMENTER not in result.roles
        assert result.default_min_approves is None

    async def test_empty_roles_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        viewer_id = await seed_viewer(uow)

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=UserId(viewer_id),
            roles=set(),
        )

        with pytest.raises(InvalidUserDataError):
            await usecase.execute(UserId(admin_id), dto)

    async def test_experimenter_config_without_role_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        viewer_id = await seed_viewer(uow)

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=UserId(viewer_id),
            roles={UserRole.VIEWER},
            default_min_approves=1,
        )

        with pytest.raises(InvalidUserDataError):
            await usecase.execute(UserId(admin_id), dto)

    async def test_viewer_cannot_update_roles(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)
        other_id = await seed_viewer(uow, suffix="_target")

        usecase = UpdateUserRolesUsecase(uow=uow)
        dto = UpdateUserRolesInput(
            target_user_id=UserId(other_id),
            roles={UserRole.ADMIN},
        )

        from src.domain.user.exceptions.permission import NotEnoughPermissionError

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)
