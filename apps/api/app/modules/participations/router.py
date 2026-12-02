"""Endpoints de Liga y participaciones. Todos operan sobre el usuario del token."""

import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Header, Query, Request, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.database import get_db
from app.core.errors import error_responses
from app.core.rate_limit import RateLimit
from app.modules.challenges.service import media_base_url
from app.modules.participations import attempts, service
from app.modules.participations.policy import IDEMPOTENCY_KEY_PATTERN
from app.modules.participations.schemas import (
    AttemptResultCreate,
    ChallengeAvailability,
    LeagueWeekResponse,
    ParticipationCreate,
    ParticipationPage,
    ParticipationResponse,
)

router = APIRouter(tags=["participations"])
DbSession = Annotated[Session, Depends(get_db)]

_create_limit = RateLimit("participation_create", limit=30, window_seconds=60)


def get_now() -> datetime:
    """Instante actual en UTC (los tests lo controlan con time-machine)."""
    return datetime.now(UTC)


def get_business_timezone(request: Request) -> ZoneInfo:
    return ZoneInfo(request.app.state.settings.business_timezone)


def get_media_url(request: Request) -> str:
    return media_base_url(request.app.state.settings.supabase_storage_public_url)


Now = Annotated[datetime, Depends(get_now)]
BusinessTimezone = Annotated[ZoneInfo, Depends(get_business_timezone)]
MediaUrl = Annotated[str, Depends(get_media_url)]
IdempotencyKey = Annotated[
    str,
    Header(
        alias="Idempotency-Key",
        pattern=IDEMPOTENCY_KEY_PATTERN,
        description="Única por intención del usuario. Repetirla con el mismo contenido devuelve "
        "la misma participación; con otro contenido, 409 `idempotency_key_reused`.",
    ),
]


@router.get(
    "/league/week",
    summary="Mi semana de Liga",
    description="Huecos de Liga de la semana actual (lunes 00:00 a lunes 00:00, hora de Madrid).",
    response_model=LeagueWeekResponse,
    responses=error_responses(401),
)
def get_league_week(
    *, user: CurrentUser, session: DbSession, now: Now, tz: BusinessTimezone, media_url: MediaUrl
) -> LeagueWeekResponse:
    return service.get_league_week(
        session, user.id, now=now, business_timezone=tz, media_url=media_url
    )


@router.get(
    "/challenges/{challenge_id}/availability",
    summary="Qué puedo hacer con este reto",
    description="Disponibilidad de Liga y Libre para el usuario, con el motivo si no lo está, y "
    "sus participaciones abiertas en el reto (para «Continuar»).",
    response_model=ChallengeAvailability,
    responses=error_responses(401, 404, 422),
)
def get_challenge_availability(
    *,
    challenge_id: uuid.UUID,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    tz: BusinessTimezone,
    media_url: MediaUrl,
) -> ChallengeAvailability:
    return service.get_availability(
        session, user.id, challenge_id, now=now, business_timezone=tz, media_url=media_url
    )


@router.post(
    "/participations",
    summary="Empezar un reto (Liga o Libre)",
    description="En Liga gasta un hueco de la semana al confirmar y no se puede deshacer. "
    "Idempotente con `Idempotency-Key`: un reintento devuelve la misma participación con el "
    "mismo código (201).",
    response_model=ParticipationResponse,
    status_code=status.HTTP_201_CREATED,
    responses=error_responses(401, 404, 409, 422, 429),
    dependencies=[Depends(_create_limit)],
)
def create_participation(
    *,
    data: ParticipationCreate,
    idempotency_key: IdempotencyKey,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    tz: BusinessTimezone,
    media_url: MediaUrl,
) -> ParticipationResponse:
    participation = service.create_participation(
        session, user.id, data, idempotency_key, now=now, business_timezone=tz
    )
    return service.to_response(participation, now, media_url)


@router.get(
    "/participations",
    summary="Mis retos",
    description="Participaciones propias, las más recientes primero. `state=active` o "
    "`state=finished` filtran; el cursor va ligado al filtro con el que se obtuvo.",
    response_model=ParticipationPage,
    responses=error_responses(401, 422),
)
def list_participations(
    *,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    media_url: MediaUrl,
    state: Annotated[Literal["active", "finished"] | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    cursor: Annotated[str | None, Query(max_length=200)] = None,
) -> ParticipationPage:
    return service.list_participations(
        session,
        user.id,
        state_filter=state,
        limit=limit,
        cursor=cursor,
        now=now,
        media_url=media_url,
    )


@router.get(
    "/participations/{participation_id}",
    summary="Una de mis participaciones",
    response_model=ParticipationResponse,
    responses=error_responses(401, 404, 422),
)
def get_participation(
    *,
    participation_id: uuid.UUID,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    media_url: MediaUrl,
) -> ParticipationResponse:
    participation = service.get_participation(session, user.id, participation_id)
    return service.to_response(participation, now, media_url)


_attempt_limit = RateLimit("attempt_write", limit=60, window_seconds=60)


@router.post(
    "/participations/{participation_id}/attempts",
    summary="Empezar el siguiente intento",
    description="Crea el intento N con la hora del servidor. Empezado cuenta como gastado aunque "
    "no se registre. Idempotente con `Idempotency-Key`. Devuelve la participación actualizada.",
    response_model=ParticipationResponse,
    status_code=status.HTTP_201_CREATED,
    responses=error_responses(401, 404, 409, 422, 429),
    dependencies=[Depends(_attempt_limit)],
)
def start_attempt(
    *,
    participation_id: uuid.UUID,
    idempotency_key: IdempotencyKey,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    media_url: MediaUrl,
) -> ParticipationResponse:
    participation = attempts.start_attempt(
        session, user.id, participation_id, idempotency_key, now=now
    )
    return service.to_response(participation, now, media_url)


@router.post(
    "/attempts/{attempt_id}/result",
    summary="Registrar el resultado de un intento",
    description="Registro manual y provisional (la validación por vídeo llega en la Fase 4): "
    "repeticiones o milisegundos. Repetir el mismo valor es idempotente; otro valor, 409. Si la "
    "semana de Liga terminó, el intento queda abandonado y no admite resultado.",
    response_model=ParticipationResponse,
    responses=error_responses(401, 404, 409, 422, 429),
    dependencies=[Depends(_attempt_limit)],
)
def submit_attempt_result(
    *,
    attempt_id: uuid.UUID,
    data: AttemptResultCreate,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    media_url: MediaUrl,
) -> ParticipationResponse:
    participation = attempts.submit_result(session, user.id, attempt_id, data.value, now=now)
    return service.to_response(participation, now, media_url)


@router.post(
    "/attempts/{attempt_id}/abandon",
    summary="Abandonar un intento",
    description="Cierra el intento en curso sin resultado; cuenta como gastado. Idempotente.",
    response_model=ParticipationResponse,
    responses=error_responses(401, 404, 409, 422, 429),
    dependencies=[Depends(_attempt_limit)],
)
def abandon_attempt(
    *,
    attempt_id: uuid.UUID,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    media_url: MediaUrl,
) -> ParticipationResponse:
    participation = attempts.abandon_attempt(session, user.id, attempt_id, now=now)
    return service.to_response(participation, now, media_url)
