from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from src.application.commands.conflict_domain.create_conflict_domain.dto import CreateConflictDomainInput
from src.application.commands.conflict_domain.create_conflict_domain.handler import CreateConflictDomainUseCase
from src.domain.conflict_domain.exceptions import ConflictDomainAlreadyExistsError
from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import seed_admin, seed_viewer

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestCreateConflictDomain:
    async def test_creates_conflict_domain(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = CreateConflictDomainUseCase(uow=uow)
        dto = CreateConflictDomainInput(
            name="checkout_page",
            policy=ConflictPolicy.MUTUAL_EXCLUSION,
            description="Checkout page experiments",
        )

        result = await usecase.execute(UserId(admin_id), dto)

        assert result.name == "checkout_page"
        assert result.policy == ConflictPolicy.MUTUAL_EXCLUSION
        assert result.description == "Checkout page experiments"

    async def test_duplicate_name_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = CreateConflictDomainUseCase(uow=uow)
        dto = CreateConflictDomainInput(
            name="unique_domain",
            policy=ConflictPolicy.PRIORITY_TIERS,
        )
        await usecase.execute(UserId(admin_id), dto)

        dto_dup = CreateConflictDomainInput(
            name="unique_domain",
            policy=ConflictPolicy.BID_BASED,
        )

        with pytest.raises(ConflictDomainAlreadyExistsError):
            await usecase.execute(UserId(admin_id), dto_dup)

    async def test_viewer_cannot_create_conflict_domain(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)

        usecase = CreateConflictDomainUseCase(uow=uow)
        dto = CreateConflictDomainInput(
            name="forbidden_domain",
            policy=ConflictPolicy.MUTUAL_EXCLUSION,
        )

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)
