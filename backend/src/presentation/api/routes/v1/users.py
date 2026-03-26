from typing import Annotated, Any
from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Query, status

from src.application.commands.user.add_approver.dto import AddApproverInput
from src.application.commands.user.add_approver.handler import AddApproverUsecase
from src.application.commands.user.create_user.dto import CreateUserInput
from src.application.commands.user.create_user.handler import CreateUserUsecase
from src.application.commands.user.deactivate_user.handler import DeactivateUserUsecase
from src.application.commands.user.remove_approver.dto import RemoveApproverInput
from src.application.commands.user.remove_approver.handler import RemoveApproverUsecase
from src.application.commands.user.update_user.dto import UpdateUserInput
from src.application.commands.user.update_user.handler import UpdateUserUsecase
from src.application.commands.user.update_user_roles.dto import UpdateUserRolesInput
from src.application.commands.user.update_user_roles.handler import UpdateUserRolesUsecase
from src.application.queries.user.get_current_user.dto import GetCurrentUserOutput
from src.application.queries.user.get_current_user.interface import GetCurrentUserQueryHandlerInterface
from src.application.queries.user.include import UserInclude
from src.domain.common.exceptions import DomainError
from src.domain.common.value_objects.unset import UNSET
from src.domain.user.exceptions import (
    ApproversNotFoundError,
    CantEditApproverFieldsError,
    InactiveUserError,
    InvalidUserDataError,
    NotEnoughPermissionError,
    UserEmailAlreadyExistsError,
    UserIsNotApproverError,
    UserNameAlreadyExistsError,
    UserNotFoundError,
)
from src.domain.user.value_objects.user_id import UserId
from src.presentation.api.dependencies.security import CurrentUserId
from src.presentation.api.exceptions import BaseError, ErrorCode
from src.presentation.api.schemas.user import (
    ApproverActionSchema,
    UserAdminUpdateSchema,
    UserApproverSchema,
    UserCreateSchema,
    UserResponseSchema,
)

router = APIRouter(prefix="/users", tags=["Users"], route_class=DishkaRoute)

_USER_ERROR_MAP: dict[type[DomainError], tuple[ErrorCode, int]] = {
    UserNotFoundError: (ErrorCode.USER_NOT_FOUND, status.HTTP_404_NOT_FOUND),
    ApproversNotFoundError: (ErrorCode.APPROVERS_NOT_FOUND, status.HTTP_404_NOT_FOUND),
    NotEnoughPermissionError: (ErrorCode.NOT_ENOUGH_PERMISSION, status.HTTP_403_FORBIDDEN),
    InactiveUserError: (ErrorCode.INACTIVE_USER, status.HTTP_403_FORBIDDEN),
    UserEmailAlreadyExistsError: (ErrorCode.USER_EMAIL_ALREADY_EXISTS, status.HTTP_409_CONFLICT),
    UserNameAlreadyExistsError: (ErrorCode.USER_NAME_ALREADY_EXISTS, status.HTTP_409_CONFLICT),
    UserIsNotApproverError: (ErrorCode.USER_IS_NOT_APPROVER, status.HTTP_400_BAD_REQUEST),
    CantEditApproverFieldsError: (ErrorCode.CANT_EDIT_APPROVER_FIELDS, status.HTTP_400_BAD_REQUEST),
    InvalidUserDataError: (ErrorCode.INVALID_USER_DATA, status.HTTP_400_BAD_REQUEST),
}


def _raise_user_error(exc: DomainError) -> None:
    mapping = _USER_ERROR_MAP.get(type(exc))
    if mapping is None:
        raise
    code, status_code = mapping
    raise BaseError(code=code, message=exc.message, status_code=status_code) from exc


def _user_output_to_response(
    output: GetCurrentUserOutput,
    include: set[UserInclude] | None = None,
) -> dict[str, Any]:
    include_set = include or set()

    data: dict[str, Any] = {
        "user_id": output.user_id.value,
        "username": output.username,
        "email": output.email,
        "full_name": output.full_name,
        "roles": list(output.roles),
        "is_active": output.is_active,
        "default_min_approves": output.default_min_approves,
        "created_at": output.created_at,
        "updated_at": output.updated_at,
    }

    if UserInclude.APPROVER_GROUP in include_set and output.approver_group is not None:
        data["approver_group"] = [
            UserApproverSchema(
                user_id=a.user_id.value,
                username=a.username,
                email=a.email,
                full_name=a.full_name,
            )
            for a in output.approver_group
        ]
    else:
        data["approver_group_ids"] = [user_id.value for user_id in output.approver_group_ids]

    return UserResponseSchema(**data).model_dump(by_alias=True, exclude_none=True)


@router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_user(
    body: UserCreateSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[CreateUserUsecase],
    query_handler: FromDishka[GetCurrentUserQueryHandlerInterface],
) -> dict[str, Any]:
    try:
        result = await usecase.execute(
            initiator_id=user_id,
            dto=CreateUserInput(
                username=body.username,
                email=body.email,
                password=body.password,
                full_name=body.full_name,
                roles=set(body.role_config.roles),
                approver_group_ids={UserId(approver_id) for approver_id in body.role_config.approver_group_ids}
                if body.role_config.approver_group_ids
                else None,
                default_min_approves=body.role_config.default_min_approves,
            ),
        )
    except DomainError as exc:
        _raise_user_error(exc)

    output = await query_handler.execute(
        initiator_id=result.user_id,
        include={UserInclude.ROLES},
    )
    return _user_output_to_response(output)


@router.get("/{user_id}")
async def get_user(
    user_id: UUID,
    current_user_id: CurrentUserId,
    query_handler: FromDishka[GetCurrentUserQueryHandlerInterface],
    include: Annotated[list[UserInclude] | None, Query()] = None,
) -> dict[str, Any]:
    include_set = set(include) if include else None
    try:
        result = await query_handler.execute(
            initiator_id=UserId(user_id),
            include=include_set,
        )
    except DomainError as exc:
        _raise_user_error(exc)

    return _user_output_to_response(result, include=include_set)


@router.patch("/update/me")
async def update_me(
    body: UserAdminUpdateSchema,
    user_id: CurrentUserId,
    update_usecase: FromDishka[UpdateUserUsecase],
    roles_usecase: FromDishka[UpdateUserRolesUsecase],
    query_handler: FromDishka[GetCurrentUserQueryHandlerInterface],
) -> dict[str, Any]:
    try:
        if body.full_name is not None or body.metadata is not None or body.username is not None:
            await update_usecase.execute(
                initiator_id=user_id,
                dto=UpdateUserInput(
                    target_user_id=user_id,
                    full_name=body.full_name,
                    metadata=body.metadata,
                    username=body.username,
                ),
            )

        if body.role_config is not None:
            await roles_usecase.execute(
                initiator_id=user_id,
                dto=UpdateUserRolesInput(
                    target_user_id=user_id,
                    roles=set(body.role_config.roles),
                    default_min_approves=body.role_config.default_min_approves
                    if body.role_config.default_min_approves is not None
                    else UNSET,
                    approver_group_ids={UserId(approver_id) for approver_id in body.role_config.approver_group_ids}
                    if body.role_config.approver_group_ids is not None
                    else UNSET,
                ),
            )

        result = await query_handler.execute(
            initiator_id=user_id,
            include={UserInclude.ROLES, UserInclude.APPROVER_GROUP},
        )
    except DomainError as exc:
        _raise_user_error(exc)

    return _user_output_to_response(result, include={UserInclude.APPROVER_GROUP})


@router.patch("/update/{user_id}")
async def update_user(
    user_id: UUID,
    body: UserAdminUpdateSchema,
    current_user_id: CurrentUserId,
    update_usecase: FromDishka[UpdateUserUsecase],
    roles_usecase: FromDishka[UpdateUserRolesUsecase],
    query_handler: FromDishka[GetCurrentUserQueryHandlerInterface],
) -> dict[str, Any]:
    target_id = UserId(user_id)

    try:
        if body.full_name is not None or body.metadata is not None or body.username is not None:
            await update_usecase.execute(
                initiator_id=current_user_id,
                dto=UpdateUserInput(
                    target_user_id=target_id,
                    full_name=body.full_name,
                    metadata=body.metadata,
                    username=body.username,
                ),
            )

        if body.role_config is not None:
            await roles_usecase.execute(
                initiator_id=current_user_id,
                dto=UpdateUserRolesInput(
                    target_user_id=target_id,
                    roles=set(body.role_config.roles),
                    default_min_approves=body.role_config.default_min_approves
                    if body.role_config.default_min_approves is not None
                    else UNSET,
                    approver_group_ids={UserId(approver_id) for approver_id in body.role_config.approver_group_ids}
                    if body.role_config.approver_group_ids is not None
                    else UNSET,
                ),
            )

        result = await query_handler.execute(
            initiator_id=target_id,
            include={UserInclude.ROLES, UserInclude.APPROVER_GROUP},
        )
    except DomainError as exc:
        _raise_user_error(exc)

    return _user_output_to_response(result, include={UserInclude.APPROVER_GROUP})


@router.post("/approver-group/add-approver", status_code=status.HTTP_204_NO_CONTENT)
async def add_approver(
    body: ApproverActionSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[AddApproverUsecase],
) -> None:
    try:
        await usecase.execute(
            initiator_id=user_id,
            dto=AddApproverInput(
                target_user_id=UserId(body.target_user_id),
                approver_id=UserId(body.approver_id),
            ),
        )
    except DomainError as exc:
        _raise_user_error(exc)


@router.post("/approver-group/remove-approver", status_code=status.HTTP_204_NO_CONTENT)
async def remove_approver(
    body: ApproverActionSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[RemoveApproverUsecase],
) -> None:
    try:
        await usecase.execute(
            initiator_id=user_id,
            dto=RemoveApproverInput(
                target_user_id=UserId(body.target_user_id),
                approver_id=UserId(body.approver_id),
            ),
        )
    except DomainError as exc:
        _raise_user_error(exc)


@router.delete("/deactivate/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_user(
    user_id: UUID,
    current_user_id: CurrentUserId,
    usecase: FromDishka[DeactivateUserUsecase],
) -> None:
    try:
        await usecase.execute(
            initiator_id=current_user_id,
            target_user_id=UserId(user_id),
        )
    except DomainError as exc:
        _raise_user_error(exc)
