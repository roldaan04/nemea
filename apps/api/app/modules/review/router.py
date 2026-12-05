"""Endpoints del panel de revisión (`/admin/*`, ADR 0012).

Seguridad, en este orden, en cada petición:
1. Token de Supabase válido (firma JWKS, `iss`, `aud`, `exp`).
2. Límite de peticiones por usuario (y otro más estricto para las decisiones).
3. Rol en `staff_members` (si no, 403 `staff_only`: no se revela nada más).
4. Sesión con segundo factor `aal2` (si no, 403 `mfa_required`), salvo en local si se desactiva.
Las respuestas llevan `Cache-Control: no-store` (contienen enlaces firmados a vídeos) y cada
acción queda en el registro de auditoría inmutable.
"""

import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, Response
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.database import get_db
from app.core.errors import error_responses
from app.core.rate_limit import RateLimit
from app.core.supabase_storage import SupabaseStorage
from app.modules.notifications.delivery import schedule_push
from app.modules.review import service
from app.modules.review.errors import MfaRequiredError
from app.modules.review.schemas import (
    RejectAttempt,
    ReviewHistory,
    ReviewQueue,
    ReviewResult,
    StaffProfile,
    ValidateAttempt,
)

# Generoso para revisar con agilidad; frena scripts y tokens robados que recorran la cola.
ADMIN_RATE_LIMIT = RateLimit("admin", limit=240, window_seconds=60)
DECISION_RATE_LIMIT = RateLimit("admin_decision", limit=60, window_seconds=60)


def no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


router = APIRouter(
    prefix="/admin",
    tags=["review"],
    dependencies=[Depends(no_store), Depends(ADMIN_RATE_LIMIT)],
)
DbSession = Annotated[Session, Depends(get_db)]


def get_reviewer(user: CurrentUser, session: DbSession, request: Request) -> service.Reviewer:
    """Personal con sesión `aal2`. El rol se comprueba antes que el MFA para no revelar nada."""
    reviewer = service.require_staff(session, user.id)
    if request.app.state.settings.admin_require_mfa and not user.has_mfa:
        raise MfaRequiredError
    return reviewer


def get_storage(request: Request) -> SupabaseStorage:
    storage: SupabaseStorage = request.app.state.supabase_storage
    return storage


def get_now() -> datetime:
    return datetime.now(UTC)


def get_business_timezone(request: Request) -> ZoneInfo:
    return ZoneInfo(request.app.state.settings.business_timezone)


StaffReviewer = Annotated[service.Reviewer, Depends(get_reviewer)]


@router.get(
    "/me",
    summary="Tu perfil de revisor",
    description="Quién eres en el panel y con qué rol. 403 `staff_only` si no eres personal; "
    "403 `mfa_required` si tu sesión no tiene segundo factor.",
    response_model=StaffProfile,
    responses=error_responses(401, 403, 429),
)
def get_staff_me(*, reviewer: StaffReviewer, session: DbSession) -> StaffProfile:
    return service.staff_profile(session, reviewer)


@router.get(
    "/reviews",
    summary="Decisiones recientes",
    description="Las tuyas; un admin ve las de todo el personal. Las más recientes primero.",
    response_model=ReviewHistory,
    responses=error_responses(401, 403, 429),
)
def list_reviews(
    *,
    reviewer: StaffReviewer,
    session: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> ReviewHistory:
    return service.review_history(session, reviewer, limit=limit)


@router.get(
    "/attempts",
    summary="Cola de intentos por validar",
    description="Intentos pendientes, los más antiguos primero, con un enlace firmado de 10 min "
    "para ver el vídeo y los criterios de validación del reto. No incluye los tuyos. Solo "
    "personal revisor; queda en la auditoría qué vídeos se han firmado.",
    response_model=ReviewQueue,
    responses=error_responses(401, 403, 422, 429),
)
def list_pending_attempts(
    *,
    reviewer: StaffReviewer,
    session: DbSession,
    storage: Annotated[SupabaseStorage, Depends(get_storage)],
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    challenge_id: uuid.UUID | None = None,
    mode: Literal["league", "free"] | None = None,
) -> ReviewQueue:
    return service.pending_queue(
        session,
        limit=limit,
        storage=storage,
        reviewer=reviewer,
        challenge_id=challenge_id,
        mode=mode,
    )


@router.post(
    "/attempts/{attempt_id}/validate",
    summary="Validar un intento",
    description="Acepta el resultado declarado o uno corregido (`value`) y recalcula el mejor "
    "resultado de la participación. Definitivo; repetir la misma decisión es idempotente.",
    response_model=ReviewResult,
    responses=error_responses(401, 403, 404, 409, 422, 429),
    dependencies=[Depends(DECISION_RATE_LIMIT)],
)
def validate_attempt(
    *,
    attempt_id: uuid.UUID,
    data: ValidateAttempt,
    reviewer: StaffReviewer,
    session: DbSession,
    now: Annotated[datetime, Depends(get_now)],
    business_timezone: Annotated[ZoneInfo, Depends(get_business_timezone)],
    request: Request,
    tasks: BackgroundTasks,
) -> ReviewResult:
    result = service.validate_attempt(
        session,
        reviewer,
        attempt_id,
        value=data.value,
        now=now,
        business_timezone=business_timezone,
    )
    schedule_push(tasks, request)  # avisos competitivos y de validación (Fases 7 y #31)
    return result


@router.post(
    "/attempts/{attempt_id}/reject",
    summary="Rechazar un intento",
    description="Rechaza el intento con un motivo que verá el usuario. Definitivo.",
    response_model=ReviewResult,
    responses=error_responses(401, 403, 404, 409, 422, 429),
    dependencies=[Depends(DECISION_RATE_LIMIT)],
)
def reject_attempt(
    *,
    attempt_id: uuid.UUID,
    data: RejectAttempt,
    reviewer: StaffReviewer,
    session: DbSession,
    now: Annotated[datetime, Depends(get_now)],
    request: Request,
    tasks: BackgroundTasks,
) -> ReviewResult:
    result = service.reject_attempt(session, reviewer, attempt_id, reason=data.reason, now=now)
    schedule_push(tasks, request)  # aviso «Intento no validado» (decisión #31)
    return result
