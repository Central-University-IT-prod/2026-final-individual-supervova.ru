from fastapi import APIRouter

from src.presentation.api.routes.v1.auth import router as auth_router
from src.presentation.api.routes.v1.conflict_domains import router as conflict_domains_router
from src.presentation.api.routes.v1.decisions import router as decisions_router
from src.presentation.api.routes.v1.events import router as events_router
from src.presentation.api.routes.v1.experiments import router as experiments_router
from src.presentation.api.routes.v1.feature_flags import router as feature_flags_router
from src.presentation.api.routes.v1.guardrails import router as guardrails_router
from src.presentation.api.routes.v1.metrics import router as metrics_router
from src.presentation.api.routes.v1.notifications import router as notifications_router
from src.presentation.api.routes.v1.reports import router as reports_router
from src.presentation.api.routes.v1.users import router as users_router

v1_router = APIRouter(prefix="/v1")
v1_router.include_router(auth_router)
v1_router.include_router(users_router)
v1_router.include_router(feature_flags_router)
v1_router.include_router(experiments_router)
v1_router.include_router(events_router)
v1_router.include_router(metrics_router)
v1_router.include_router(guardrails_router)
v1_router.include_router(conflict_domains_router)
v1_router.include_router(decisions_router)
v1_router.include_router(reports_router)
v1_router.include_router(notifications_router)
