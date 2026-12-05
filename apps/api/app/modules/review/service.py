"""Revisión de intentos por vídeo (Fase 4): cola, validar y rechazar.

- Solo el personal (`staff_members`) revisa, y nunca sus propios intentos.
- La decisión es definitiva: `pending` → `validated` | `rejected`. Repetir la misma decisión es
  idempotente; cambiarla, 409.
- Al validar, el revisor puede corregir el resultado declarado. `best_result` de la participación
  (R9) se recalcula en la misma transacción con los intentos validados.
- Orden de bloqueo: el cerrojo del AUTOR del intento (`lock_user`) primero, como cualquier
  escritura sobre sus datos competitivos.
- Validar un intento de Liga recalcula los puntos de todo su grupo (reto, semana) en la misma
  transacción (Fase 5, `ranking.service.recompute_group`). Rechazar no cambia `best_result`, así
  que no altera puntos.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased, joinedload, selectinload

from app.core.locks import lock_user
from app.core.supabase_storage import StorageUnavailableError, SupabaseStorage
from app.modules.challenges.models import Challenge
from app.modules.economy import achievements
from app.modules.economy.ledger import Ledger
from app.modules.economy.rewards import reward_validation
from app.modules.notifications import competitive, events
from app.modules.participations.attempts import validate_result_bounds
from app.modules.participations.models import Attempt, Participation
from app.modules.participations.policy import REVIEW_VIDEO_URL_TTL_SECONDS
from app.modules.profiles.models import Profile
from app.modules.ranking.models import ParticipationScore
from app.modules.ranking.seasons import season_of
from app.modules.ranking.service import recompute_group
from app.modules.review import audit
from app.modules.review.errors import (
    AttemptAlreadyReviewedError,
    AttemptNotReviewableError,
    CannotReviewOwnAttemptError,
    ReviewAttemptNotFoundError,
    StaffOnlyError,
)
from app.modules.review.models import StaffMember
from app.modules.review.schemas import (
    PendingAttempt,
    ReviewHistory,
    ReviewHistoryItem,
    ReviewQueue,
    ReviewResult,
    StaffProfile,
)

STAFF_ROLES = ("validator", "admin")


@dataclass(frozen=True, slots=True)
class Reviewer:
    user_id: uuid.UUID
    role: str


def require_staff(session: Session, user_id: uuid.UUID) -> Reviewer:
    """Raises: StaffOnlyError si el usuario no es personal revisor."""
    member = session.get(StaffMember, user_id)
    if member is None:
        raise StaffOnlyError
    return Reviewer(member.user_id, member.role)


def staff_profile(session: Session, reviewer: Reviewer) -> StaffProfile:
    """Perfil público del revisor y su rol, para el panel."""
    profile = session.get(Profile, reviewer.user_id)
    if profile is None:  # el rol cae en cascada con el perfil: no debería pasar
        raise StaffOnlyError
    return StaffProfile(
        user_id=profile.id,
        username=profile.username,
        display_name=profile.display_name,
        role="admin" if reviewer.role == "admin" else "validator",
    )


def pending_queue(
    session: Session,
    *,
    limit: int,
    storage: SupabaseStorage,
    reviewer: Reviewer | None,
    challenge_id: uuid.UUID | None = None,
    mode: str | None = None,
) -> ReviewQueue:
    """Intentos pendientes, los más antiguos primero (FIFO: la primera página siempre es la cola).

    Los intentos propios del revisor no se listan (no puede revisarlos). Si Storage no firma un
    enlace, el intento se lista igual sin `video_url` (no bloquea la cola). Qué vídeos se han
    firmado para quién queda en la auditoría (`queue_viewed`); `reviewer` nulo = terminal.
    """
    filters = [Attempt.validation_status == "pending"]
    if reviewer is not None:
        filters.append(Participation.user_id != reviewer.user_id)
    if challenge_id is not None:
        filters.append(Participation.challenge_id == challenge_id)
    if mode is not None:
        filters.append(Participation.mode == mode)
    base = (
        select(Attempt)
        .join(Participation, Attempt.participation_id == Participation.id)
        .where(*filters)
    )
    total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = session.execute(
        base.add_columns(Profile.username)
        .join(Profile, Participation.user_id == Profile.id)
        .options(joinedload(Attempt.participation).joinedload(Participation.challenge))
        .order_by(Attempt.submitted_at, Attempt.id)
        .limit(limit)
    ).all()
    items = [_pending_item(attempt, username, storage) for attempt, username in rows]
    signed = [str(item.attempt_id) for item in items if item.video_url is not None]
    if signed:
        audit.record(
            session,
            reviewer.user_id if reviewer else None,
            "queue_viewed",
            details={"signed_video_attempt_ids": signed},
        )
        session.commit()
    return ReviewQueue(items=items, total_pending=total)


def review_history(session: Session, reviewer: Reviewer, *, limit: int) -> ReviewHistory:
    """Decisiones recientes: las propias para un revisor; las de todos para un admin."""
    reviewer_profile = aliased(Profile)
    query = (
        select(Attempt, Profile.username, reviewer_profile.username)
        .join(Participation, Attempt.participation_id == Participation.id)
        .join(Profile, Participation.user_id == Profile.id)
        .outerjoin(reviewer_profile, reviewer_profile.id == Attempt.reviewed_by)
        .where(Attempt.validation_status.in_(("validated", "rejected")))
        .options(joinedload(Attempt.participation).joinedload(Participation.challenge))
        .order_by(Attempt.reviewed_at.desc(), Attempt.id)
        .limit(limit)
    )
    if reviewer.role != "admin":
        query = query.where(Attempt.reviewed_by == reviewer.user_id)
    items = []
    for attempt, username, reviewer_username in session.execute(query).all():
        participation = attempt.participation
        items.append(
            ReviewHistoryItem(
                attempt_id=attempt.id,
                username=username,
                challenge_title=participation.challenge.title,
                metric_kind=participation.metric_kind,
                unit_label=participation.challenge.unit_label,
                mode=participation.mode,
                declared_value=attempt.result_value or 0,
                validation_status=(
                    "validated" if attempt.validation_status == "validated" else "rejected"
                ),
                validated_value=attempt.validated_value,
                rejection_reason=attempt.rejection_reason,
                reviewed_at=attempt.reviewed_at or attempt.submitted_at or attempt.started_at,
                reviewer_username=reviewer_username,
            )
        )
    return ReviewHistory(items=items)


def _pending_item(attempt: Attempt, username: str, storage: SupabaseStorage) -> PendingAttempt:
    participation = attempt.participation
    challenge = participation.challenge
    return PendingAttempt(
        attempt_id=attempt.id,
        participation_id=participation.id,
        username=username,
        challenge_id=challenge.id,
        challenge_title=challenge.title,
        metric_kind=participation.metric_kind,
        unit_label=challenge.unit_label,
        better=participation.better,
        time_limit_seconds=challenge.time_limit_seconds,
        scoring=challenge.scoring,
        validation=challenge.validation,
        mode=participation.mode,
        number=attempt.number,
        declared_value=attempt.result_value or 0,
        video_duration_ms=attempt.video_duration_ms,
        submitted_at=attempt.submitted_at or attempt.started_at,
        video_url=_signed_video(storage, attempt.video_path),
    )


def validate_attempt(
    session: Session,
    reviewer: Reviewer,
    attempt_id: uuid.UUID,
    *,
    value: int | None,
    now: datetime,
    business_timezone: ZoneInfo,
) -> ReviewResult:
    """Valida un intento (con el valor declarado o el corregido) y recalcula el mejor resultado.

    Si es de Liga, recalcula también los puntos del grupo (R21).

    Raises:
        ReviewAttemptNotFoundError, CannotReviewOwnAttemptError, AttemptNotReviewableError,
        AttemptAlreadyReviewedError, ResultOutOfRangeError.
    """
    participation, attempt = _lock_and_load(session, reviewer, attempt_id)
    accepted = attempt.result_value if value is None else value
    if attempt.validation_status == "validated" and accepted == attempt.validated_value:
        return _result(attempt, participation)
    if attempt.validation_status != "pending":
        raise AttemptAlreadyReviewedError(attempt.validation_status or "none")
    if accepted is None:
        raise AttemptNotReviewableError(attempt.status)
    validate_result_bounds(participation, accepted)

    attempt.validation_status = "validated"
    attempt.validated_value = accepted
    attempt.reviewed_at = now
    attempt.reviewed_by = reviewer.user_id
    participation.best_result = _best_validated(participation)
    audit.record(
        session,
        reviewer.user_id,
        "attempt_validated",
        target_user_id=participation.user_id,
        attempt_id=attempt.id,
        details={
            "declared_value": attempt.result_value,
            "accepted_value": accepted,
            "corrected": accepted != attempt.result_value,
            "mode": participation.mode,
        },
    )
    session.flush()
    # Fase 7: foto previa para los avisos de «te han superado» y «han batido tu récord».
    league_week_start = participation.league_week_start if participation.mode == "league" else None
    watch = competitive.watch(
        session,
        participation,
        season_of(participation.created_at, business_timezone).id if league_week_start else None,
    )
    # Fase 6: recompensas (R15, R22, R24), puntos y recompensas del grupo, y logros (R25), todo en
    # esta transacción. Las recompensas solo nacen aquí, en la transición a `validated`.
    ledger = Ledger()
    reward_validation(session, ledger, participation, now=now, business_timezone=business_timezone)
    podium: set[uuid.UUID] = set()
    if league_week_start is not None:
        podium = recompute_group(
            session,
            participation.challenge_id,
            league_week_start,
            now=now,
            business_timezone=business_timezone,
            ledger=ledger,
        )
    ledger.flush(session, now=now)
    unlocked = achievements.evaluate(session, ledger, {participation.user_id, *podium}, now=now)
    competitive.announce(session, watch, now=now)
    _announce_validation(session, participation, now=now)
    for user_id, achievement in unlocked:
        notice = events.achievement_unlocked(
            key=achievement.key, title=achievement.title, reward_xp=achievement.reward_xp
        )
        events.notify(session, user_id, notice, actor_id=None, now=now)
    session.commit()
    return _result(attempt, participation)


def _announce_validation(session: Session, participation: Participation, *, now: datetime) -> None:
    """Aviso «Intento validado» al autor (decisión #31), con su puesto y puntos si es de Liga."""
    challenge = session.get(Challenge, participation.challenge_id)
    if challenge is None or participation.best_result is None:
        return
    score = session.get(ParticipationScore, participation.id, populate_existing=True)
    notice = events.attempt_validated(
        participation_id=participation.id,
        challenge_title=challenge.title,
        result=events.format_result(
            participation.best_result, challenge.metric_kind or "count", challenge.unit_label
        ),
        league_rank=score.rank if score else None,
        league_points=score.points if score else None,
    )
    events.notify(session, participation.user_id, notice, actor_id=None, now=now)


def reject_attempt(
    session: Session, reviewer: Reviewer, attempt_id: uuid.UUID, *, reason: str, now: datetime
) -> ReviewResult:
    """Rechaza un intento con un motivo visible para el usuario. No cuenta para R9.

    Raises:
        ReviewAttemptNotFoundError, CannotReviewOwnAttemptError, AttemptNotReviewableError,
        AttemptAlreadyReviewedError.
    """
    participation, attempt = _lock_and_load(session, reviewer, attempt_id)
    if attempt.validation_status == "rejected":
        return _result(attempt, participation)
    if attempt.validation_status != "pending":
        raise AttemptAlreadyReviewedError(attempt.validation_status or "none")

    attempt.validation_status = "rejected"
    attempt.rejection_reason = reason.strip()
    attempt.reviewed_at = now
    attempt.reviewed_by = reviewer.user_id
    audit.record(
        session,
        reviewer.user_id,
        "attempt_rejected",
        target_user_id=participation.user_id,
        attempt_id=attempt.id,
        details={"declared_value": attempt.result_value, "mode": participation.mode},
    )
    challenge = session.get(Challenge, participation.challenge_id)
    notice = events.attempt_rejected(
        participation_id=participation.id,
        challenge_title=challenge.title if challenge else "Tu reto",
        reason=reason.strip(),
    )
    events.notify(session, participation.user_id, notice, actor_id=None, now=now)
    session.commit()
    return _result(attempt, participation)


def _lock_and_load(
    session: Session, reviewer: Reviewer, attempt_id: uuid.UUID
) -> tuple[Participation, Attempt]:
    owner_id = session.scalar(
        select(Participation.user_id)
        .join(Attempt, Attempt.participation_id == Participation.id)
        .where(Attempt.id == attempt_id)
    )
    if owner_id is None:
        raise ReviewAttemptNotFoundError
    if owner_id == reviewer.user_id:
        raise CannotReviewOwnAttemptError
    lock_user(session, owner_id)
    participation = session.scalars(
        select(Participation)
        .join(Attempt, Attempt.participation_id == Participation.id)
        .where(Attempt.id == attempt_id)
        .options(selectinload(Participation.attempts))
        .execution_options(populate_existing=True)
    ).one()
    attempt = next(a for a in participation.attempts if a.id == attempt_id)
    if attempt.status != "submitted":
        raise AttemptNotReviewableError(attempt.status)
    return participation, attempt


def _best_validated(participation: Participation) -> int | None:
    values = [
        a.validated_value
        for a in participation.attempts
        if a.validation_status == "validated" and a.validated_value is not None
    ]
    if not values:
        return None
    return max(values) if participation.better == "higher" else min(values)


def _result(attempt: Attempt, participation: Participation) -> ReviewResult:
    return ReviewResult(
        attempt_id=attempt.id,
        validation_status=attempt.validation_status or "none",
        validated_value=attempt.validated_value,
        rejection_reason=attempt.rejection_reason,
        reviewed_at=attempt.reviewed_at,
        participation_best_result=participation.best_result,
    )


def _signed_video(storage: SupabaseStorage, path: str | None) -> str | None:
    if path is None:
        return None
    try:
        return storage.create_signed_download(path, REVIEW_VIDEO_URL_TTL_SECONDS)
    except StorageUnavailableError:
        return None
