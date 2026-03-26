from uuid import UUID

from src.application.commands.feature_flag.update_feature_flag.dto import (
    UpdateFeatureFlagInput,
    UpdateFeatureFlagOutput,
)
from src.application.commands.feature_flag.update_feature_flag.mapper import entity_to_output
from src.application.interfaces.uow import UnitOfWork
from src.domain.common.value_objects.unset import UnsetType
from src.domain.feature_flag.exceptions import FeatureFlagNotFoundError
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from src.domain.user.value_objects.permission import Permission
from src.domain.user.value_objects.user_id import UserId


class UpdateFeatureFlagUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
    ) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        flag_id: UUID,
        dto: UpdateFeatureFlagInput,
    ) -> UpdateFeatureFlagOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_FEATURE_FLAGS)
            flag = await uow.feature_flags.get_by_id(FeatureFlagId(flag_id))
            if flag is None:
                msg = f"Feature flag with id '{flag_id}' not found"
                raise FeatureFlagNotFoundError(msg)

            if not isinstance(dto.default_value, UnsetType):
                flag.update_default_value(dto.default_value)
            if not isinstance(dto.description, UnsetType):
                flag.set_description(dto.description)
            if not isinstance(dto.metadata, UnsetType):
                flag.set_metadata(dto.metadata)

            await uow.feature_flags.save(flag)
            await uow.commit()

        return entity_to_output(flag)
