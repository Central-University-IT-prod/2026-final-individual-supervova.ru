from __future__ import annotations

from typing import TYPE_CHECKING, Any

from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from src.infrastructure.di.container import create_container
from src.presentation.api.error_handlers import base_error_handler, validation_error_handler
from src.presentation.api.exceptions import BaseError
from src.presentation.api.middleware import StructlogMiddleware
from src.presentation.api.routes.lifespan import lifespan
from src.presentation.api.routes.ops import router as ops_router
from src.presentation.api.routes.v1 import v1_router

if TYPE_CHECKING:
    from src.infrastructure.config.settings import Settings


def create_app(
    app_settings: Settings | None = None,
    app_lifespan: Any = None,
) -> FastAPI:
    effective_lifespan = app_lifespan if app_lifespan is not None else lifespan
    application = FastAPI(root_path="/api", debug=False, lifespan=effective_lifespan)
    application.add_middleware(StructlogMiddleware)
    application.add_exception_handler(BaseError, base_error_handler)  # type: ignore[arg-type]
    application.add_exception_handler(RequestValidationError, validation_error_handler)  # type: ignore[arg-type]
    application.include_router(ops_router)
    application.include_router(v1_router)
    return application


app = create_app()
container = create_container()
setup_dishka(container, app)
