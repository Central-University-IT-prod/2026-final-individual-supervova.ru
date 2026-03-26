from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from src.application.commands.feature_flag.update_feature_flag.dto import UpdateFeatureFlagInput
from src.application.commands.feature_flag.update_feature_flag.handler import UpdateFeatureFlagUsecase
from src.domain.feature_flag.exceptions import FeatureFlagNotFoundError
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import seed_admin, seed_feature_flag, seed_viewer

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestUpdateFeatureFlag:
    async def test_update_default_value(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="update_val_flag")

        usecase = UpdateFeatureFlagUsecase(uow=uow)
        dto = UpdateFeatureFlagInput(default_value=True)

        result = await usecase.execute(UserId(admin_id), flag.id, dto)

        assert result.default_value is True

    async def test_update_description(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="update_desc_flag")

        usecase = UpdateFeatureFlagUsecase(uow=uow)
        dto = UpdateFeatureFlagInput(description="New description")

        result = await usecase.execute(UserId(admin_id), flag.id, dto)

        assert result.description == "New description"

    async def test_nonexistent_key_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        from uuid6 import uuid7

        admin_id = await seed_admin(uow)

        usecase = UpdateFeatureFlagUsecase(uow=uow)
        dto = UpdateFeatureFlagInput(description="Ghost")

        with pytest.raises(FeatureFlagNotFoundError):
            await usecase.execute(UserId(admin_id), uuid7(), dto)

    async def test_viewer_cannot_update_flag(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        viewer_id = await seed_viewer(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="viewer_update_flag")

        usecase = UpdateFeatureFlagUsecase(uow=uow)
        dto = UpdateFeatureFlagInput(description="Hacked")

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), flag.id, dto)
