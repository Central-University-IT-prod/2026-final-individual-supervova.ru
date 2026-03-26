from typing import Any
from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, status

from src.application.commands.report.generate_report.dto import GenerateReportInput
from src.application.commands.report.generate_report.handler import GenerateReportUsecase
from src.application.queries.report.get_report.interface import (
    GetReportQueryHandlerInterface,
)
from src.domain.common.exceptions import DomainError
from src.domain.experiment.exceptions import ExperimentNotFoundError
from src.domain.report.exceptions import InvalidReportDataError, ReportNotFoundError
from src.domain.user.exceptions import NotEnoughPermissionError
from src.presentation.api.dependencies.security import CurrentUserId
from src.presentation.api.exceptions import BaseError, ErrorCode
from src.presentation.api.schemas.report import (
    ConflictPolicyStatsResponseSchema,
    ConflictStatsResponseSchema,
    GenerateReportSchema,
    GetReportResponseSchema,
    GuardrailTriggerResponseSchema,
    MetricDynamicsPointSchema,
    MetricResultResponseSchema,
    ReportResponseSchema,
)

router = APIRouter(prefix="/reports", tags=["Reports"], route_class=DishkaRoute)

_REPORT_ERROR_MAP: dict[type[DomainError], tuple[ErrorCode, int]] = {
    ReportNotFoundError: (ErrorCode.REPORT_NOT_FOUND, status.HTTP_404_NOT_FOUND),
    ExperimentNotFoundError: (ErrorCode.EXPERIMENT_NOT_FOUND, status.HTTP_404_NOT_FOUND),
    InvalidReportDataError: (ErrorCode.BAD_REQUEST, status.HTTP_400_BAD_REQUEST),
    NotEnoughPermissionError: (ErrorCode.NOT_ENOUGH_PERMISSION, status.HTTP_403_FORBIDDEN),
}


def _raise_report_error(exc: DomainError) -> None:
    mapping = _REPORT_ERROR_MAP.get(type(exc))
    if mapping is None:
        raise exc
    code, status_code = mapping
    raise BaseError(code=code, message=exc.message, status_code=status_code) from exc


def _build_conflict_stats(cs: Any) -> dict[str, Any] | None:
    if cs is None:
        return None
    return ConflictStatsResponseSchema(
        win_rate=cs.win_rate,
        per_policy=[
            ConflictPolicyStatsResponseSchema(
                conflict_type=ps.conflict_type,
                win_count=ps.win_count,
                lose_count=ps.lose_count,
                win_rate=ps.win_rate,
            )
            for ps in cs.per_policy
        ],
    ).model_dump(by_alias=True)


def _build_guardrail_triggers(triggers: list) -> list[dict[str, Any]]:
    return [
        GuardrailTriggerResponseSchema(
            guardrail_id=t.guardrail_id,
            metric_id=t.metric_id,
            threshold=t.threshold,
            observation_window_seconds=t.observation_window_seconds,
            action=t.action,
            actual_metric_value=t.actual_metric_value,
            triggered_at=t.triggered_at,
        ).model_dump(by_alias=True, exclude_none=True)
        for t in triggers
    ]


@router.post(
    "/generate",
    status_code=status.HTTP_201_CREATED,
    response_model=ReportResponseSchema,
    response_model_by_alias=True,
)
async def generate_report(
    body: GenerateReportSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[GenerateReportUsecase],
) -> dict[str, Any]:
    try:
        result = await usecase.execute(
            _initiator_id=user_id,
            dto=GenerateReportInput(
                experiment_id=body.experiment_id,
                from_=body.from_,
                to=body.to,
            ),
        )
    except DomainError as exc:
        _raise_report_error(exc)

    return ReportResponseSchema(
        id=result.id,
        experiment_id=result.experiment_id,
        from_=result.from_,
        to=result.to,
        metric_results=[
            MetricResultResponseSchema(
                metric_id=mr.metric_id,
                variant_id=mr.variant_id,
                value=mr.value,
            )
            for mr in result.metric_results
        ],
        conflict_stats=_build_conflict_stats(result.conflict_stats),
        guardrail_triggers=_build_guardrail_triggers(result.guardrail_triggers),
        metric_dynamics=[
            MetricDynamicsPointSchema(
                metric_id=d.metric_id,
                variant_id=d.variant_id,
                value=d.value,
                computed_at=d.computed_at,
            )
            for d in result.metric_dynamics
        ],
    ).model_dump(by_alias=True, exclude_none=True)


@router.get(
    "/{report_id}",
    response_model=GetReportResponseSchema,
    response_model_by_alias=True,
)
async def get_report(
    report_id: UUID,
    user_id: CurrentUserId,
    query_handler: FromDishka[GetReportQueryHandlerInterface],
) -> dict[str, Any]:
    result = await query_handler.execute(report_id=report_id)
    if result is None:
        raise BaseError(
            code=ErrorCode.REPORT_NOT_FOUND,
            message=f"Report {report_id} not found",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    return GetReportResponseSchema(
        id=result.id,
        experiment_id=result.experiment_id,
        from_=result.from_,
        to=result.to,
        metric_results=[
            MetricResultResponseSchema(
                metric_id=mr.metric_id,
                variant_id=mr.variant_id,
                value=mr.value,
            )
            for mr in result.metric_results
        ],
        conflict_stats=_build_conflict_stats(result.conflict_stats),
        guardrail_triggers=_build_guardrail_triggers(result.guardrail_triggers),
        metric_dynamics=[
            MetricDynamicsPointSchema(
                metric_id=d.metric_id,
                variant_id=d.variant_id,
                value=d.value,
                computed_at=d.computed_at,
            )
            for d in result.metric_dynamics
        ],
        created_at=result.created_at,
        updated_at=result.updated_at,
    ).model_dump(by_alias=True, exclude_none=True)
