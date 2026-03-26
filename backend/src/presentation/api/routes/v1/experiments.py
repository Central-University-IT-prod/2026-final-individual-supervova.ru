from typing import Annotated, Any
from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Query, status

from src.application.commands.experiment.archive_experiment.dto import ArchiveExperimentInput
from src.application.commands.experiment.archive_experiment.handler import ArchiveExperimentUsecase
from src.application.commands.experiment.complete_experiment.dto import CompleteExperimentInput
from src.application.commands.experiment.complete_experiment.handler import CompleteExperimentUsecase
from src.application.commands.experiment.create_experiment.dto import CreateExperimentInput, VariantInput
from src.application.commands.experiment.create_experiment.handler import CreateExperimentUsecase
from src.application.commands.experiment.pause_experiment.dto import PauseExperimentInput
from src.application.commands.experiment.pause_experiment.handler import PauseExperimentUsecase
from src.application.commands.experiment.reopen_experiment.dto import ReopenExperimentInput
from src.application.commands.experiment.reopen_experiment.handler import ReopenExperimentUsecase
from src.application.commands.experiment.resume_experiment.dto import ResumeExperimentInput
from src.application.commands.experiment.resume_experiment.handler import ResumeExperimentUsecase
from src.application.commands.experiment.review_experiment.dto import ReviewExperimentInput
from src.application.commands.experiment.review_experiment.handler import ReviewExperimentUsecase
from src.application.commands.experiment.start_experiment.dto import StartExperimentInput
from src.application.commands.experiment.start_experiment.handler import StartExperimentUsecase
from src.application.commands.experiment.submit_for_review.dto import SubmitForReviewInput
from src.application.commands.experiment.submit_for_review.handler import SubmitForReviewUsecase
from src.application.commands.experiment.update_experiment.dto import (
    UpdateExperimentInput,
    UpdateVariantInput,
)
from src.application.commands.experiment.update_experiment.handler import UpdateExperimentUsecase
from src.application.queries.experiment.get_experiment.interface import GetExperimentQueryHandlerInterface
from src.application.queries.experiment.include import ExperimentInclude
from src.application.queries.experiment.list_experiments.interface import ListExperimentsQueryHandlerInterface
from src.domain.common.exceptions import DomainError, IsArchivedError
from src.domain.common.value_objects.unset import UNSET
from src.domain.experiment.exceptions import (
    ExperimentAlreadyExistsForFlagError,
    ExperimentNotFoundError,
    InvalidExperimentDataError,
    InvalidExperimentTransitionError,
    VariantValueTypeMismatchError,
)
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.feature_flag.exceptions import FeatureFlagNotFoundError
from src.domain.user.exceptions import (
    CannotReviewOwnExperimentError,
    NotEnoughPermissionError,
    UserIsNotApproverError,
)
from src.presentation.api.dependencies.security import CurrentUserId
from src.presentation.api.exceptions import BaseError, ErrorCode
from src.presentation.api.schemas.experiment import (
    CompleteExperimentSchema,
    CompletionDecisionResponseSchema,
    ExperimentCreateSchema,
    ExperimentDetailQueryResponseSchema,
    ExperimentDetailQueryVariantSchema,
    ExperimentListItemSchema,
    ExperimentListResponseSchema,
    ExperimentResponseSchema,
    ExperimentUpdateSchema,
    ReviewExperimentSchema,
    ReviewResponseSchema,
    VariantResponseSchema,
)

router = APIRouter(prefix="/experiments", tags=["Experiments"], route_class=DishkaRoute)

_EXPERIMENT_ERROR_MAP: dict[type[DomainError], tuple[ErrorCode, int]] = {
    ExperimentNotFoundError: (ErrorCode.EXPERIMENT_NOT_FOUND, status.HTTP_404_NOT_FOUND),
    InvalidExperimentDataError: (ErrorCode.BAD_REQUEST, status.HTTP_400_BAD_REQUEST),
    InvalidExperimentTransitionError: (ErrorCode.INVALID_EXPERIMENT_TRANSITION, status.HTTP_409_CONFLICT),
    ExperimentAlreadyExistsForFlagError: (
        ErrorCode.EXPERIMENT_ALREADY_EXISTS_FOR_FLAG,
        status.HTTP_409_CONFLICT,
    ),
    VariantValueTypeMismatchError: (ErrorCode.VARIANT_VALUE_TYPE_MISMATCH, status.HTTP_400_BAD_REQUEST),
    FeatureFlagNotFoundError: (ErrorCode.FEATURE_FLAG_NOT_FOUND, status.HTTP_404_NOT_FOUND),
    IsArchivedError: (ErrorCode.BAD_REQUEST, status.HTTP_400_BAD_REQUEST),
    NotEnoughPermissionError: (ErrorCode.NOT_ENOUGH_PERMISSION, status.HTTP_403_FORBIDDEN),
    UserIsNotApproverError: (ErrorCode.USER_IS_NOT_APPROVER, status.HTTP_403_FORBIDDEN),
    CannotReviewOwnExperimentError: (ErrorCode.CANNOT_REVIEW_OWN_EXPERIMENT, status.HTTP_403_FORBIDDEN),
}


def _raise_experiment_error(exc: DomainError) -> None:
    mapping = _EXPERIMENT_ERROR_MAP.get(type(exc))
    if mapping is None:
        raise exc
    code, status_code = mapping
    raise BaseError(code=code, message=exc.message, status_code=status_code) from exc


def _build_response(result: Any) -> dict[str, Any]:
    completion = None
    if result.completion_decision is not None:
        completion = CompletionDecisionResponseSchema(
            reason=result.completion_decision.reason,
            comment=result.completion_decision.comment,
            winner_variant_name=result.completion_decision.winner_variant_name,
        )

    return ExperimentResponseSchema(
        experiment_id=result.experiment_id,
        revision_id=result.revision_id,
        feature_flag_id=result.feature_flag_id,
        owner_id=result.owner_id,
        name=result.name,
        status=result.status,
        config_version=result.config_version,
        audience_share=result.audience_share,
        variants=[
            VariantResponseSchema(
                name=v.name,
                value=v.value,
                weight=v.weight,
                is_control=v.is_control,
            )
            for v in result.variants
        ],
        description=result.description,
        primary_metric_id=result.primary_metric_id,
        metric_ids=result.metric_ids,
        guardrail_ids=result.guardrail_ids,
        priority=result.priority,
        bid=result.bid,
        completion_decision=completion,
        reviews=[
            ReviewResponseSchema(
                review_id=r.review_id,
                action=r.action,
                approver_id=r.approver_id,
                comment=r.comment,
                created_at=r.created_at,
            )
            for r in result.reviews
        ],
        created_at=result.created_at,
        updated_at=result.updated_at,
    ).model_dump(by_alias=True, exclude_none=True)


@router.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    response_model=ExperimentResponseSchema,
    response_model_by_alias=True,
)
async def create_experiment(
    body: ExperimentCreateSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[CreateExperimentUsecase],
) -> dict[str, Any]:
    try:
        result = await usecase.execute(
            initiator_id=user_id,
            dto=CreateExperimentInput(
                flag_key=body.flag_key,
                name=body.name,
                audience_share=body.audience_share,
                variants=[
                    VariantInput(
                        name=v.name,
                        value=v.value,
                        weight=v.weight,
                        is_control=v.is_control,
                    )
                    for v in body.variants
                ],
                description=body.description,
                targeting_rule_raw=body.targeting_rule_raw,
                primary_metric_id=body.primary_metric_id,
                metric_ids=body.metric_ids,
                guardrail_ids=body.guardrail_ids,
            ),
        )
    except DomainError as exc:
        _raise_experiment_error(exc)

    return _build_response(result)


@router.patch(
    "/update/{experiment_id}",
    response_model=ExperimentResponseSchema,
    response_model_by_alias=True,
)
async def update_experiment(
    experiment_id: UUID,
    body: ExperimentUpdateSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[UpdateExperimentUsecase],
) -> dict[str, Any]:
    try:
        result = await usecase.execute(
            initiator_id=user_id,
            dto=UpdateExperimentInput(
                experiment_id=experiment_id,
                name=body.name if body.name is not None else UNSET,
                audience_share=body.audience_share if body.audience_share is not None else UNSET,
                variants=[
                    UpdateVariantInput(
                        name=v.name,
                        value=v.value,
                        weight=v.weight,
                        is_control=v.is_control,
                    )
                    for v in body.variants
                ]
                if body.variants is not None
                else UNSET,
                description=body.description if body.description is not None else UNSET,
                targeting_rule_raw=body.targeting_rule_raw if body.targeting_rule_raw is not None else UNSET,
                primary_metric_id=body.primary_metric_id if body.primary_metric_id is not None else UNSET,
                metric_ids=body.metric_ids if body.metric_ids is not None else UNSET,
                guardrail_ids=body.guardrail_ids if body.guardrail_ids is not None else UNSET,
            ),
        )
    except DomainError as exc:
        _raise_experiment_error(exc)

    return _build_response(result)


@router.post(
    "/{experiment_id}/submit-for-review",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def submit_for_review(
    experiment_id: UUID,
    user_id: CurrentUserId,
    usecase: FromDishka[SubmitForReviewUsecase],
) -> None:
    try:
        await usecase.execute(
            initiator_id=user_id,
            dto=SubmitForReviewInput(experiment_id=experiment_id),
        )
    except DomainError as exc:
        _raise_experiment_error(exc)


@router.post(
    "/{experiment_id}/review",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def review_experiment(
    experiment_id: UUID,
    body: ReviewExperimentSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[ReviewExperimentUsecase],
) -> None:
    try:
        await usecase.execute(
            initiator_id=user_id,
            dto=ReviewExperimentInput(
                experiment_id=experiment_id,
                action=body.action,
                comment=body.comment,
            ),
        )
    except DomainError as exc:
        _raise_experiment_error(exc)


@router.post(
    "/{experiment_id}/start",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def start_experiment(
    experiment_id: UUID,
    user_id: CurrentUserId,
    usecase: FromDishka[StartExperimentUsecase],
) -> None:
    try:
        await usecase.execute(
            initiator_id=user_id,
            dto=StartExperimentInput(experiment_id=experiment_id),
        )
    except DomainError as exc:
        _raise_experiment_error(exc)


@router.post(
    "/{experiment_id}/pause",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def pause_experiment(
    experiment_id: UUID,
    user_id: CurrentUserId,
    usecase: FromDishka[PauseExperimentUsecase],
) -> None:
    try:
        await usecase.execute(
            initiator_id=user_id,
            dto=PauseExperimentInput(experiment_id=experiment_id),
        )
    except DomainError as exc:
        _raise_experiment_error(exc)


@router.post(
    "/{experiment_id}/resume",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def resume_experiment(
    experiment_id: UUID,
    user_id: CurrentUserId,
    usecase: FromDishka[ResumeExperimentUsecase],
) -> None:
    try:
        await usecase.execute(
            initiator_id=user_id,
            dto=ResumeExperimentInput(experiment_id=experiment_id),
        )
    except DomainError as exc:
        _raise_experiment_error(exc)


@router.post(
    "/{experiment_id}/complete",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def complete_experiment(
    experiment_id: UUID,
    body: CompleteExperimentSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[CompleteExperimentUsecase],
) -> None:
    try:
        await usecase.execute(
            initiator_id=user_id,
            dto=CompleteExperimentInput(
                experiment_id=experiment_id,
                reason=body.reason,
                comment=body.comment,
                winner_variant_name=body.winner_variant_name,
            ),
        )
    except DomainError as exc:
        _raise_experiment_error(exc)


@router.post(
    "/{experiment_id}/reopen",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def reopen_experiment(
    experiment_id: UUID,
    user_id: CurrentUserId,
    usecase: FromDishka[ReopenExperimentUsecase],
) -> None:
    try:
        await usecase.execute(
            initiator_id=user_id,
            dto=ReopenExperimentInput(experiment_id=experiment_id),
        )
    except DomainError as exc:
        _raise_experiment_error(exc)


@router.delete(
    "/{experiment_id}/archive",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def archive_experiment(
    experiment_id: UUID,
    user_id: CurrentUserId,
    usecase: FromDishka[ArchiveExperimentUsecase],
) -> None:
    try:
        await usecase.execute(
            initiator_id=user_id,
            dto=ArchiveExperimentInput(experiment_id=experiment_id),
        )
    except DomainError as exc:
        _raise_experiment_error(exc)


@router.get(
    "/{experiment_id}",
    response_model=ExperimentDetailQueryResponseSchema,
    response_model_by_alias=True,
)
async def get_experiment(
    experiment_id: UUID,
    user_id: CurrentUserId,
    query_handler: FromDishka[GetExperimentQueryHandlerInterface],
    include: Annotated[list[ExperimentInclude] | None, Query()] = None,
) -> dict[str, Any]:
    try:
        result = await query_handler.execute(
            experiment_id=experiment_id,
            include=frozenset(include) if include else None,
        )
    except DomainError as exc:
        _raise_experiment_error(exc)

    if result is None:
        raise BaseError(
            code=ErrorCode.EXPERIMENT_NOT_FOUND,
            message=f"Experiment {experiment_id} not found",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    completion = None
    if result.completion_decision is not None:
        cd = result.completion_decision
        completion = CompletionDecisionResponseSchema(
            reason=cd.reason,
            comment=cd.comment,
            winner_variant_name=cd.winner_variant_name,
        )

    return ExperimentDetailQueryResponseSchema(
        experiment_id=result.experiment_id,
        revision_id=result.revision_id,
        flag_key=result.flag_key,
        owner_id=result.owner_id,
        name=result.name,
        status=result.status,
        config_version=result.config_version,
        audience_share=result.audience_share,
        variants=[
            ExperimentDetailQueryVariantSchema(
                name=v.name,
                value=v.value,
                weight=v.weight,
                is_control=v.is_control,
            )
            for v in result.variants
        ],
        description=result.description,
        primary_metric_id=result.primary_metric_id,
        metric_ids=result.metric_ids,
        guardrail_ids=result.guardrail_ids,
        created_at=result.created_at,
        updated_at=result.updated_at,
        owner=result.owner,
        metrics=result.metrics,
        guardrails=result.guardrails,
        conflict_domains=result.conflict_domains,
        feature_flag=result.feature_flag,
        completion_decision=completion,
    ).model_dump(by_alias=True, exclude_none=True)


@router.get(
    "",
    response_model=ExperimentListResponseSchema,
    response_model_by_alias=True,
)
async def list_experiments(
    user_id: CurrentUserId,
    query_handler: FromDishka[ListExperimentsQueryHandlerInterface],
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    experiment_status: Annotated[ExperimentStatus | None, Query(alias="status")] = None,
    include: Annotated[list[ExperimentInclude] | None, Query()] = None,
) -> dict[str, Any]:
    try:
        result = await query_handler.execute(
            initiator_id=user_id,
            limit=limit,
            offset=offset,
            status=experiment_status,
            include=frozenset(include) if include else None,
        )
    except DomainError as exc:
        _raise_experiment_error(exc)

    return ExperimentListResponseSchema(
        items=[
            ExperimentListItemSchema(
                experiment_id=item.experiment_id,
                revision_id=item.revision_id,
                flag_key=item.flag_key,
                owner_id=item.owner_id,
                name=item.name,
                status=item.status,
                config_version=item.config_version,
                audience_share=item.audience_share,
                created_at=item.created_at,
                updated_at=item.updated_at,
                owner=item.owner,
                feature_flag=item.feature_flag,
            )
            for item in result.items
        ],
        total=result.total,
        limit=result.limit,
        offset=result.offset,
    ).model_dump(by_alias=True, exclude_none=True)
