from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

router = APIRouter(tags=["Ops"])


@router.get("/health")
async def health() -> JSONResponse:
    return JSONResponse({"status": "ok"}, status_code=status.HTTP_200_OK)


@router.get("/ready")
async def ready() -> JSONResponse:
    return JSONResponse({"status": "ok"}, status_code=status.HTTP_200_OK)
