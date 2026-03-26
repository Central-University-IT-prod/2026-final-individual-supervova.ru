from datetime import UTC, datetime
from typing import Any

from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.presentation.api.exceptions import BaseError, ErrorCode


def _build_response(code: ErrorCode, message: str, path: str) -> dict[str, Any]:
    return {
        "code": code,
        "message": message,
        "timestamp": datetime.now(tz=UTC).isoformat(),
        "path": path,
    }


async def base_error_handler(request: Request, exc: BaseError) -> JSONResponse:
    response = _build_response(exc.code, exc.message, request.url.path)
    if exc.details:
        response["details"] = exc.details
    return JSONResponse(status_code=exc.status_code, content=response)


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    is_json_related = any(
        elem for elem in exc.errors() if "json" in elem["type"] or elem["type"] == "model_attributes_type"
    )

    if is_json_related:
        response = _build_response(ErrorCode.BAD_REQUEST, "Некорректный json", request.url.path)
        response["details"] = {"hint": "Проверьте запятые/кавычки"}
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content=response)

    response = _build_response(ErrorCode.VALIDATION_ERROR, "Некоторые поля не прошли валидацию", request.url.path)
    field_errors: list[dict[str, Any]] = []
    for error in exc.errors():
        field_error: dict[str, Any] = {
            "field": ".".join(str(part) for part in error["loc"][1:]),
            "issue": error["msg"],
        }
        if error["msg"] != "Field required":
            field_error["rejectedValue"] = error["input"]
        field_errors.append(field_error)
    response["fieldErrors"] = field_errors
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content=response)
