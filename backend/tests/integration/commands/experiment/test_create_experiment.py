from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

import pytest

from src.application.commands.experiment.create_experiment.dto import (
    CreateExperimentInput,
    VariantInput,
)
from src.application.commands.experiment.create_experiment.handler import CreateExperimentUsecase
from src.domain.common.exceptions import IsArchivedError
from src.domain.experiment.exceptions import (
    ExperimentAlreadyExistsForFlagError,
    VariantValueTypeMismatchError,
)
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.feature_flag.exceptions import FeatureFlagNotFoundError
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import (
    seed_admin,
    seed_experiment_with_revision,
    seed_experimenter,
    seed_feature_flag,
    seed_viewer,
)

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestCreateExperiment:
    async def test_creates_experiment(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        experimenter_id = await seed_experimenter(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="create_exp_flag")

        usecase = CreateExperimentUsecase(uow=uow)
        dto = CreateExperimentInput(
            flag_key="create_exp_flag",
            name="My Experiment",
            audience_share=Decimal("1.0"),
            variants=[
                VariantInput(name="control", value=False, weight=Decimal("0.5"), is_control=True),
                VariantInput(name="treatment", value=True, weight=Decimal("0.5"), is_control=False),
            ],
        )

        result = await usecase.execute(UserId(experimenter_id), dto)

        assert result.name == "My Experiment"
        assert result.status == ExperimentStatus.DRAFT
        assert result.feature_flag_id == flag.id
        assert len(result.variants) == 2

    async def test_nonexistent_flag_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        experimenter_id = await seed_experimenter(uow)

        usecase = CreateExperimentUsecase(uow=uow)
        dto = CreateExperimentInput(
            flag_key="nonexistent_flag_key",
            name="Ghost Experiment",
            audience_share=Decimal("1.0"),
            variants=[
                VariantInput(name="control", value=False, weight=Decimal("1.0"), is_control=True),
            ],
        )

        with pytest.raises(FeatureFlagNotFoundError):
            await usecase.execute(UserId(experimenter_id), dto)

    async def test_archived_flag_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        experimenter_id = await seed_experimenter(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="archived_exp_flag")

        from sqlalchemy import update

        from src.infrastructure.persistence.postgres.models.feature_flag import FeatureFlagModel

        async with uow as u:
            await u.session.execute(
                update(FeatureFlagModel).where(FeatureFlagModel.id == flag.id).values(is_archived=True)
            )
            await u.commit()

        usecase = CreateExperimentUsecase(uow=uow)
        dto = CreateExperimentInput(
            flag_key="archived_exp_flag",
            name="Archived Flag Experiment",
            audience_share=Decimal("1.0"),
            variants=[
                VariantInput(name="control", value=False, weight=Decimal("1.0"), is_control=True),
            ],
        )

        with pytest.raises(IsArchivedError):
            await usecase.execute(UserId(experimenter_id), dto)

    async def test_active_experiment_on_same_flag_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        experimenter_id = await seed_experimenter(uow)
        flag = await seed_feature_flag(uow, owner_id=admin_id, key="active_dup_flag")
        await seed_experiment_with_revision(
            uow,
            flag_id=flag.id,
            owner_id=admin_id,
            status=ExperimentStatus.RUNNING,
        )

        usecase = CreateExperimentUsecase(uow=uow)
        dto = CreateExperimentInput(
            flag_key="active_dup_flag",
            name="Duplicate Experiment",
            audience_share=Decimal("1.0"),
            variants=[
                VariantInput(name="control", value=False, weight=Decimal("1.0"), is_control=True),
            ],
        )

        with pytest.raises(ExperimentAlreadyExistsForFlagError):
            await usecase.execute(UserId(experimenter_id), dto)

    async def test_variant_value_type_mismatch_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        experimenter_id = await seed_experimenter(uow)
        from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType

        await seed_feature_flag(
            uow,
            owner_id=admin_id,
            key="mismatch_flag",
            value_type=FlagValueType.INTEGER,
            default_value=0,
        )

        usecase = CreateExperimentUsecase(uow=uow)
        dto = CreateExperimentInput(
            flag_key="mismatch_flag",
            name="Mismatch Experiment",
            audience_share=Decimal("1.0"),
            variants=[
                VariantInput(name="control", value="not_an_int", weight=Decimal("1.0"), is_control=True),
            ],
        )

        with pytest.raises(VariantValueTypeMismatchError):
            await usecase.execute(UserId(experimenter_id), dto)

    async def test_viewer_cannot_create_experiment(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)
        admin_id = await seed_admin(uow)
        await seed_feature_flag(uow, owner_id=admin_id, key="viewer_exp_flag")

        usecase = CreateExperimentUsecase(uow=uow)
        dto = CreateExperimentInput(
            flag_key="viewer_exp_flag",
            name="Viewer Experiment",
            audience_share=Decimal("1.0"),
            variants=[
                VariantInput(name="control", value=False, weight=Decimal("1.0"), is_control=True),
            ],
        )

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)
