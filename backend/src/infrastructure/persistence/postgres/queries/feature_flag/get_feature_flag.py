from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from src.application.queries.feature_flag.get_feature_flag.dto import (
    FeatureFlagOwnerOutput,
    GetFeatureFlagOutput,
)
from src.application.queries.feature_flag.include import FeatureFlagInclude
from src.domain.feature_flag.exceptions import FeatureFlagNotFoundError
from src.domain.user.value_objects.permission import Permission
from src.infrastructure.persistence.postgres.models.feature_flag import FeatureFlagModel

if TYPE_CHECKING:
    from uuid import UUID

    from src.domain.user.value_objects.user_id import UserId
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresGetFeatureFlagQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        flag_id: UUID,
        include: set[FeatureFlagInclude] | None = None,
    ) -> GetFeatureFlagOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.VIEW_EXPERIMENTS)
            include = include or set()

            stmt = select(FeatureFlagModel).where(FeatureFlagModel.id == flag_id)

            if FeatureFlagInclude.OWNER in include:
                stmt = stmt.options(joinedload(FeatureFlagModel.owner))

            result = await uow.session.scalars(stmt)
            model = result.first()

        if model is None:
            msg = f"Feature flag with id '{flag_id}' not found"
            raise FeatureFlagNotFoundError(msg)

        owner_dto = None
        if FeatureFlagInclude.OWNER in include and model.owner:
            owner_dto = FeatureFlagOwnerOutput(
                user_id=model.owner.id,
                username=model.owner.username,
                email=model.owner.email,
                full_name=model.owner.full_name,
            )

        return GetFeatureFlagOutput(
            id=model.id,
            key=model.key,
            value_type=model.value_type,
            default_value=model.default_value,
            description=model.description,
            metadata=model.flag_metadata,
            is_archived=model.is_archived,
            owner_id=model.owner_id,
            created_at=model.created_at,
            updated_at=model.updated_at,
            owner=owner_dto,
        )
