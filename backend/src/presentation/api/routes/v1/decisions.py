from typing import Any
from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, status

from src.application.commands.decision.make_decision.dto import MakeDecisionInput
from src.application.commands.decision.make_decision.handler import MakeDecisionUseCase
from src.application.queries.decision.get_decision.interface import (
    GetDecisionQueryHandlerInterface,
)
from src.presentation.api.exceptions import BaseError, ErrorCode
from src.presentation.api.schemas.decision import (
    FlagDecisionResponseSchema,
    GetDecisionFlagResultSchema,
    GetDecisionResponseSchema,
    MakeDecisionResponseSchema,
    MakeDecisionSchema,
)

router = APIRouter(prefix="/decisions", tags=["Decisions"], route_class=DishkaRoute)


@router.post(
    "/make",
    status_code=status.HTTP_200_OK,
    response_model=MakeDecisionResponseSchema,
    response_model_by_alias=True,
)
async def make_decision(
    body: MakeDecisionSchema,
    usecase: FromDishka[MakeDecisionUseCase],
) -> dict[str, Any]:
    result = await usecase.execute(
        MakeDecisionInput(
            subject_id=body.subject_id,
            flag_keys=body.flag_keys,
            attributes=body.attributes,
        ),
    )

    return MakeDecisionResponseSchema(
        decision_id=result.decision_id,
        subject_id=result.subject_id,
        flags=[
            FlagDecisionResponseSchema(
                flag_key=flag.flag_key,
                value=flag.value,
                is_experiment_applied=flag.is_experiment_applied,
                status=flag.status,
                experiment_id=flag.experiment_id,
                variant_name=flag.variant_name,
            )
            for flag in result.flags
        ],
    ).model_dump(by_alias=True, exclude_none=True)


@router.get(
    "/{decision_id}",
    response_model=GetDecisionResponseSchema,
    response_model_by_alias=True,
)
async def get_decision(
    decision_id: UUID,
    query_handler: FromDishka[GetDecisionQueryHandlerInterface],
) -> dict[str, Any]:
    result = await query_handler.execute(decision_id=decision_id)
    if result is None:
        raise BaseError(
            code=ErrorCode.BAD_REQUEST,
            message=f"Decision {decision_id} not found",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    return GetDecisionResponseSchema(
        decision_id=result.decision_id,
        subject_id=result.subject_id,
        subject_attributes=result.subject_attributes,
        flags=[
            GetDecisionFlagResultSchema(
                flag_key=flag.flag_key,
                value=flag.value,
                experiment_id=flag.experiment_id,
                variant_name=flag.variant_name,
                is_experiment_applied=flag.is_experiment_applied,
            )
            for flag in result.flags
        ],
        created_at=result.created_at.isoformat(),
        updated_at=result.updated_at.isoformat(),
    ).model_dump(by_alias=True, exclude_none=True)
