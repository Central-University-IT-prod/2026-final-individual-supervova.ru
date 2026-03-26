from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from uuid6 import uuid7

from src.application.commands.experiment.update_experiment.dto import UpdateExperimentInput
from src.application.commands.experiment.update_experiment.handler import UpdateExperimentUsecase
from src.domain.experiment.exceptions import ExperimentNotFoundError
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import (
    seed_admin,
    seed_experiment_with_revision,
    seed_feature_flag,
    seed_viewer,
)

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestUpdateExperiment:
    async def test_update_name(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="upd_name_flag")
        experiment, _ = await seed_experiment_with_revision(uow, flag_id=flag.id, owner_id=admin_id)

        usecase = UpdateExperimentUsecase(uow=uow)
        dto = UpdateExperimentInput(
            experiment_id=experiment.id,
            name="Updated Experiment Name",
        )

        result = await usecase.execute(UserId(admin_id), dto)

        assert result.name == "Updated Experiment Name"

    async def test_update_description(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="upd_desc_flag")
        experiment, _ = await seed_experiment_with_revision(uow, flag_id=flag.id, owner_id=admin_id)

        usecase = UpdateExperimentUsecase(uow=uow)
        dto = UpdateExperimentInput(
            experiment_id=experiment.id,
            description="New experiment description",
        )

        result = await usecase.execute(UserId(admin_id), dto)

        assert result.description == "New experiment description"

    async def test_nonexistent_experiment_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = UpdateExperimentUsecase(uow=uow)
        dto = UpdateExperimentInput(
            experiment_id=uuid7(),
            name="Ghost",
        )

        with pytest.raises(ExperimentNotFoundError):
            await usecase.execute(UserId(admin_id), dto)

    async def test_viewer_cannot_update_experiment(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)
        admin_id = await seed_admin(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="viewer_upd_exp_flag")
        experiment, _ = await seed_experiment_with_revision(uow, flag_id=flag.id, owner_id=admin_id)

        usecase = UpdateExperimentUsecase(uow=uow)
        dto = UpdateExperimentInput(
            experiment_id=experiment.id,
            name="Hacked",
        )

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)
