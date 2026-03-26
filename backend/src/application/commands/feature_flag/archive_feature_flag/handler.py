from __future__ import annotations

from typing import TYPE_CHECKING

from src.domain.feature_flag.exceptions import FeatureFlagNotFoundError
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from src.domain.user.value_objects.permission import Permission

if TYPE_CHECKING:
    from uuid import UUID

    from src.application.interfaces.uow import UnitOfWork
    from src.domain.user.value_objects.user_id import UserId


class ArchiveFeatureFlagUsecase:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        flag_id: UUID,
    ) -> None:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_FEATURE_FLAGS)

            flag = await uow.feature_flags.get_by_id(FeatureFlagId(flag_id))
            if flag is None:
                msg = f"Feature flag with id '{flag_id}' not found"
                raise FeatureFlagNotFoundError(msg)

            flag.is_archived = True
            await uow.feature_flags.save(flag)
            await uow.commit()
