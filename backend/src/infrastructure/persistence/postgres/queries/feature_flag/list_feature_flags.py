from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from src.application.queries.feature_flag.include import FeatureFlagInclude
from src.application.queries.feature_flag.list_feature_flags.dto import (
    FeatureFlagOwnerOutput,
    ListFeatureFlagsItem,
    ListFeatureFlagsOutput,
)
from src.domain.user.value_objects.permission import Permission
from src.infrastructure.persistence.postgres.models.feature_flag import FeatureFlagModel

if TYPE_CHECKING:
    from src.domain.user.value_objects.user_id import UserId
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresListFeatureFlagsQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        limit: int,
        offset: int,
        include: set[FeatureFlagInclude] | None = None,
    ) -> ListFeatureFlagsOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.VIEW_EXPERIMENTS)
            include_set = include or set()

            count_stmt = select(func.count()).select_from(FeatureFlagModel)
            total = (await uow.session.scalar(count_stmt)) or 0

            stmt = select(FeatureFlagModel).order_by(FeatureFlagModel.created_at.desc()).limit(limit).offset(offset)

            if FeatureFlagInclude.OWNER in include_set:
                stmt = stmt.options(joinedload(FeatureFlagModel.owner))

            result = await uow.session.scalars(stmt)
            models = result.all()

        items = []
        for model in models:
            owner_dto = None
            if FeatureFlagInclude.OWNER in include_set and model.owner:
                owner_dto = FeatureFlagOwnerOutput(
                    user_id=model.owner.id,
                    username=model.owner.username,
                    email=model.owner.email,
                    full_name=model.owner.full_name,
                )

            items.append(
                ListFeatureFlagsItem(
                    id=model.id,
                    key=model.key,
                    value_type=model.value_type,
                    default_value=model.default_value,
                    description=model.description,
                    is_archived=model.is_archived,
                    created_at=model.created_at,
                    updated_at=model.updated_at,
                    owner=owner_dto,
                )
            )

        return ListFeatureFlagsOutput(
            items=items,
            limit=limit,
            offset=offset,
            total=total,
        )
