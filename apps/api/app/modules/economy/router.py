"""Endpoints del monedero, la progresión y las celebraciones (`/me/*`). Solo lectura, salvo marcar
una celebración como vista: saldos y recompensas los decide el backend (CLAUDE.md, regla 3)."""

import uuid
from datetime import UTC, datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.database import get_db
from app.core.errors import error_responses
from app.modules.economy import service
from app.modules.economy.schemas import (
    AchievementList,
    CelebrationList,
    MovementPage,
    RecordList,
    WalletResponse,
)

router = APIRouter(prefix="/me", tags=["economy"])
DbSession = Annotated[Session, Depends(get_db)]
MOVEMENTS_DEFAULT_LIMIT = 30
MOVEMENTS_MAX_LIMIT = 50


def get_now() -> datetime:
    return datetime.now(UTC)


def get_business_timezone(request: Request) -> ZoneInfo:
    return ZoneInfo(request.app.state.settings.business_timezone)


Now = Annotated[datetime, Depends(get_now)]


@router.get(
    "/wallet",
    summary="Mi monedero y nivel",
    description="Monedas, diamantes, XP y nivel, y el bonus de Liga que te queda esta semana.",
    response_model=WalletResponse,
    responses=error_responses(401, 404),
)
def get_wallet(
    user: CurrentUser,
    session: DbSession,
    now: Now,
    business_timezone: Annotated[ZoneInfo, Depends(get_business_timezone)],
) -> WalletResponse:
    return service.get_wallet(session, user.id, now=now, business_timezone=business_timezone)


@router.get(
    "/wallet/movements",
    summary="Movimientos del monedero",
    description="Asientos de monedas, bonus de Liga, diamantes y XP, los más recientes primero.",
    response_model=MovementPage,
    responses=error_responses(401, 422),
)
def list_movements(
    *,
    user: CurrentUser,
    session: DbSession,
    limit: Annotated[int, Query(ge=1, le=MOVEMENTS_MAX_LIMIT)] = MOVEMENTS_DEFAULT_LIMIT,
    cursor: Annotated[str | None, Query(max_length=200)] = None,
) -> MovementPage:
    return service.list_movements(session, user.id, limit=limit, cursor=cursor)


@router.get(
    "/achievements",
    summary="Mis logros",
    description="Todos los logros, con la fecha en que desbloqueaste los tuyos (R25).",
    response_model=AchievementList,
    responses=error_responses(401),
)
def list_achievements(user: CurrentUser, session: DbSession) -> AchievementList:
    return service.list_achievements(session, user.id)


@router.get(
    "/records",
    summary="Mis récords",
    description="Tu mejor resultado validado en cada reto, en Liga o Libre (R24).",
    response_model=RecordList,
    responses=error_responses(401),
)
def list_records(user: CurrentUser, session: DbSession) -> RecordList:
    return service.list_records(session, user.id)


@router.get(
    "/celebrations",
    summary="Celebraciones pendientes",
    description="Récords, logros, subidas de nivel y cierres de temporada que aún no has visto.",
    response_model=CelebrationList,
    responses=error_responses(401),
)
def list_celebrations(user: CurrentUser, session: DbSession) -> CelebrationList:
    return service.pending_celebrations(session, user.id)


@router.post(
    "/celebrations/{celebration_id}/seen",
    summary="Marcar celebración como vista",
    description="Idempotente.",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(401, 404),
)
def mark_celebration_seen(
    celebration_id: uuid.UUID, user: CurrentUser, session: DbSession, now: Now
) -> Response:
    service.mark_celebration_seen(session, user.id, celebration_id, now=now)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
