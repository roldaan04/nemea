"""Healthchecks: vivo (`/health`) y listo para servir (`/health/ready`)."""

from typing import Annotated, Literal

import structlog
from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db, ping
from app.core.errors import AppError, ErrorResponse

router = APIRouter(prefix="/health", tags=["health"])
logger = structlog.get_logger(__name__)


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str


@router.get(
    "",
    summary="Liveness",
    description="Indica que el proceso está vivo. No consulta dependencias externas.",
    response_model=HealthResponse,
)
def health(request: Request) -> HealthResponse:
    return HealthResponse(status="ok", version=request.app.version)


@router.get(
    "/ready",
    summary="Readiness",
    description="Indica que la API puede atender peticiones: la base de datos responde.",
    response_model=HealthResponse,
    responses={503: {"model": ErrorResponse, "description": "Base de datos no disponible"}},
)
def ready(request: Request, session: Annotated[Session, Depends(get_db)]) -> HealthResponse:
    try:
        ping(session)
    except SQLAlchemyError as exc:
        logger.warning("database_unavailable", error_type=type(exc).__name__)
        raise AppError(
            code="database_unavailable",
            message="El servicio no está disponible en este momento.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        ) from exc
    return HealthResponse(status="ok", version=request.app.version)
