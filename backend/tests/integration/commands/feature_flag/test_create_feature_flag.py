from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from src.application.commands.feature_flag.create_feature_flag.dto import CreateFeatureFlagInput
from src.application.commands.feature_flag.create_feature_flag.handler import CreateFeatureFlagUsecase
from src.domain.feature_flag.exceptions import (
    FeatureFlagKeyAlreadyExistsError,
    OwnerIsInactiveError,
)
from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import seed_admin, seed_viewer

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestCreateFeatureFlag:
    async def test_creates_boolean_flag(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = CreateFeatureFlagUsecase(uow=uow)
        dto = CreateFeatureFlagInput(
            key="enable_dark_mode",
            value_type=FlagValueType.BOOLEAN,
            default_value=False,
            owner_id=admin_id,
            description="Dark mode toggle",
        )

        result = await usecase.execute(UserId(admin_id), dto)

        assert result.key == "enable_dark_mode"
        assert result.value_type == FlagValueType.BOOLEAN
        assert result.default_value is False
        assert result.description == "Dark mode toggle"

    async def test_creates_string_flag(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = CreateFeatureFlagUsecase(uow=uow)
        dto = CreateFeatureFlagInput(
            key="banner_text",
            value_type=FlagValueType.STRING,
            default_value="Welcome!",
            owner_id=admin_id,
        )

        result = await usecase.execute(UserId(admin_id), dto)

        assert result.key == "banner_text"
        assert result.value_type == FlagValueType.STRING

    async def test_duplicate_key_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = CreateFeatureFlagUsecase(uow=uow)
        dto = CreateFeatureFlagInput(
            key="unique_flag",
            value_type=FlagValueType.BOOLEAN,
            default_value=True,
            owner_id=admin_id,
        )
        await usecase.execute(UserId(admin_id), dto)

        dto_dup = CreateFeatureFlagInput(
            key="unique_flag",
            value_type=FlagValueType.BOOLEAN,
            default_value=False,
            owner_id=admin_id,
        )

        with pytest.raises(FeatureFlagKeyAlreadyExistsError):
            await usecase.execute(UserId(admin_id), dto_dup)

    async def test_nonexistent_owner_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        from uuid6 import uuid7

        usecase = CreateFeatureFlagUsecase(uow=uow)
        dto = CreateFeatureFlagInput(
            key="ghost_owner_flag",
            value_type=FlagValueType.BOOLEAN,
            default_value=False,
            owner_id=uuid7(),
        )

        with pytest.raises(OwnerIsInactiveError):
            await usecase.execute(UserId(admin_id), dto)

    async def test_viewer_cannot_create_flag(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)

        usecase = CreateFeatureFlagUsecase(uow=uow)
        dto = CreateFeatureFlagInput(
            key="viewer_flag",
            value_type=FlagValueType.BOOLEAN,
            default_value=False,
            owner_id=viewer_id,
        )

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)
