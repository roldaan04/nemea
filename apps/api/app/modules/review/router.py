"""Endpoints de revisión de intentos (`/admin/*`): solo personal de `staff_members`."""

import uuid
from datetime import UTC, datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.database import get_db
from app.core.errors import error_responses
from app.core.supabase_storage import SupabaseStorage
from app.modules.notifications.delivery import schedule_push
from app.modules.review import service
from app.modules.review.schemas import RejectAttempt, ReviewQueue, ReviewResult, ValidateAttempt

router = APIRouter(prefix="/admin", tags=["review"])
DbSession = Annotated[Session, Depends(get_db)]


def get_reviewer(user: CurrentUser, session: DbSession) -> service.Reviewer:
    return service.require_staff(session, user.id)


def get_storage(request: Request) -> SupabaseStorage:
    storage: SupabaseStorage = request.app.state.supabase_storage
    return storage


def get_now() -> datetime:
    return datetime.now(UTC)


def get_business_timezone(request: Request) -> ZoneInfo:
    return ZoneInfo(request.app.state.settings.business_timezone)


StaffReviewer = Annotated[service.Reviewer, Depends(get_reviewer)]


@router.get(
    "/attempts",
    summary="Cola de intentos por validar",
    description="Intentos pendientes, los más antiguos primero, con un enlace firmado de 10 min "
    "para ver el vídeo. Solo personal revisor.",
    response_model=ReviewQueue,
    responses=error_responses(401, 403),
)
def list_pending_attempts(
    *,
    _reviewer: StaffReviewer,
    session: DbSession,
    storage: Annotated[SupabaseStorage, Depends(get_storage)],
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> ReviewQueue:
    return service.pending_queue(session, limit=limit, storage=storage)


@router.post(
    "/attempts/{attempt_id}/validate",
    summary="Validar un intento",
    description="Acepta el resultado declarado o uno corregido (`value`) y recalcula el mejor "
    "resultado de la participación. Definitivo; repetir la misma decisión es idempotente.",
    response_model=ReviewResult,
    responses=error_responses(401, 403, 404, 409, 422),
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
    schedule_push(tasks, request)  # avisos competitivos (Fase 7)
    return result


@router.post(
    "/attempts/{attempt_id}/reject",
    summary="Rechazar un intento",
    description="Rechaza el intento con un motivo que verá el usuario. Definitivo.",
    response_model=ReviewResult,
    responses=error_responses(401, 403, 404, 409, 422),
)
def reject_attempt(
    *,
    attempt_id: uuid.UUID,
    data: RejectAttempt,
    reviewer: StaffReviewer,
    session: DbSession,
    now: Annotated[datetime, Depends(get_now)],
) -> ReviewResult:
    return service.reject_attempt(session, reviewer, attempt_id, reason=data.reason, now=now)
