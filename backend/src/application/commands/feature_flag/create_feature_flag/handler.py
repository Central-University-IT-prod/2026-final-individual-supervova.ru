from src.application.commands.feature_flag.create_feature_flag.dto import (
    CreateFeatureFlagInput,
    CreateFeatureFlagOutput,
)
from src.application.commands.feature_flag.create_feature_flag.mapper import (
    entity_to_output,
    input_to_entity,
)
from src.application.interfaces.uow import UnitOfWork
from src.domain.feature_flag.exceptions import OwnerIsInactiveError
from src.domain.user.value_objects.permission import Permission
from src.domain.user.value_objects.user_id import UserId


class CreateFeatureFlagUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
    ) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        dto: CreateFeatureFlagInput,
    ) -> CreateFeatureFlagOutput:
        flag_create = input_to_entity(dto)

        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_FEATURE_FLAGS)

            if flag_create.owner_id is not None:
                check_result = await uow.users.check_active([flag_create.owner_id])
                if not check_result.is_ok():
                    msg = "Owner user does not exist or is not active"
                    raise OwnerIsInactiveError(msg)

            result = await uow.feature_flags.save(flag_create)
            await uow.commit()

        return entity_to_output(result)
