"""Casos de uso de los intentos (Fase 3: resultado manual y provisional).

Ciclo de vida (ADR 0004):
- `start_attempt` crea el intento N (`in_progress`) con la hora del servidor. Empezado cuenta
  como gastado (antitrampas).
- `submit_result` lo cierra con resultado (`submitted`); `abandon_attempt`, sin él (`abandoned`).
- Al cerrarse el último intento posible, la misma transacción fija `completed_at`.
- Si la semana de Liga terminó, un intento en curso queda `abandoned` (fecha: fin de semana) y no
  admite resultado. La lectura ya lo muestra así; la primera escritura lo persiste.

Orden de bloqueo: `lock_user` primero, igual que el resto de escrituras del usuario.
"""

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.locks import lock_user
from app.modules.participations.errors import (
    AttemptInProgressError,
    AttemptLimitReachedError,
    AttemptNotFoundError,
    AttemptNotInProgressError,
    IdempotencyKeyReusedError,
    ParticipationClosedError,
    ResultOutOfRangeError,
)
from app.modules.participations.models import Attempt, Participation, state_of
from app.modules.participations.policy import (
    MAX_COUNT_RESULT,
    MAX_TIME_RESULT_MS,
    MIN_TIME_RESULT_MS,
)
from app.modules.participations.service import get_participation


def start_attempt(
    session: Session,
    user_id: uuid.UUID,
    participation_id: uuid.UUID,
    idempotency_key: str,
    *,
    now: datetime,
) -> Participation:
    """Empieza el siguiente intento. Idempotente por `idempotency_key`.

    Raises:
        ParticipationNotFoundError: no existe o es de otro usuario.
        IdempotencyKeyReusedError: la clave ya se usó para otra participación.
        AttemptLimitReachedError: ya se usaron todos los intentos (R7).
        ParticipationClosedError: semana de Liga cerrada.
        AttemptInProgressError: ya hay un intento en curso.
    """
    lock_user(session, user_id)
    participation = get_participation(session, user_id, participation_id)

    if any(a.idempotency_key == idempotency_key for a in participation.attempts):
        return participation
    if _key_used_elsewhere(session, user_id, idempotency_key):
        raise IdempotencyKeyReusedError
    if len(participation.attempts) >= participation.max_attempts:
        raise AttemptLimitReachedError(participation.max_attempts)
    _ensure_open(session, participation, now)
    in_progress = next((a for a in participation.attempts if a.status == "in_progress"), None)
    if in_progress is not None:
        raise AttemptInProgressError(in_progress.id)

    # Fase 8 (R8): aquí se exigirá el anuncio antes del intento N+1 a usuarios Free. El número de
    # intentos es el mismo para todos y nunca cambia (R7, R26).
    session.add(
        Attempt(
            participation_id=participation.id,
            number=len(participation.attempts) + 1,
            status="in_progress",
            started_at=now,
            idempotency_key=idempotency_key,
        )
    )
    session.commit()
    return get_participation(session, user_id, participation_id)


def submit_result(
    session: Session, user_id: uuid.UUID, attempt_id: uuid.UUID, value: int, *, now: datetime
) -> Participation:
    """Registra el resultado (manual, provisional) del intento en curso.

    Repetir la misma llamada (mismo valor) devuelve el mismo estado; con otro valor, 409.

    Raises:
        AttemptNotFoundError: no existe o es de otro usuario.
        ParticipationClosedError: la semana de Liga terminó (el intento queda abandonado).
        AttemptNotInProgressError: el intento ya estaba cerrado.
        ResultOutOfRangeError: fuera de las cotas técnicas provisionales.
    """
    lock_user(session, user_id)
    participation, attempt = _load_attempt(session, user_id, attempt_id)
    if attempt.status == "submitted" and attempt.result_value == value:
        return participation
    _ensure_open(session, participation, now)
    if attempt.status != "in_progress":
        raise AttemptNotInProgressError(attempt.status)
    _validate_result(participation, value)

    attempt.status = "submitted"
    attempt.result_value = value
    attempt.submitted_at = now
    # Regla R9 (decisión #3): cuenta el mejor intento.
    participation.best_result = _better_of(participation, participation.best_result, value)
    _complete_if_exhausted(participation, now)
    session.commit()
    return get_participation(session, user_id, participation.id)


def abandon_attempt(
    session: Session, user_id: uuid.UUID, attempt_id: uuid.UUID, *, now: datetime
) -> Participation:
    """Cierra el intento en curso sin resultado: cuenta como gastado. Idempotente.

    Raises:
        AttemptNotFoundError: no existe o es de otro usuario.
        AttemptNotInProgressError: el intento ya tenía resultado.
    """
    lock_user(session, user_id)
    participation, attempt = _load_attempt(session, user_id, attempt_id)
    if _persist_week_end(participation, now) or attempt.status == "abandoned":
        session.commit()
        return get_participation(session, user_id, participation.id)
    if attempt.status != "in_progress":
        raise AttemptNotInProgressError(attempt.status)

    attempt.status = "abandoned"
    attempt.abandoned_at = now
    _complete_if_exhausted(participation, now)
    session.commit()
    return get_participation(session, user_id, participation.id)


def _load_attempt(
    session: Session, user_id: uuid.UUID, attempt_id: uuid.UUID
) -> tuple[Participation, Attempt]:
    participation_id = session.scalar(
        select(Attempt.participation_id)
        .join(Participation)
        .where(Attempt.id == attempt_id, Participation.user_id == user_id)
    )
    if participation_id is None:
        raise AttemptNotFoundError
    participation = get_participation(session, user_id, participation_id)
    attempt = next(a for a in participation.attempts if a.id == attempt_id)
    return participation, attempt


def _key_used_elsewhere(session: Session, user_id: uuid.UUID, key: str) -> bool:
    return (
        session.scalar(
            select(Attempt.id)
            .join(Participation)
            .where(Participation.user_id == user_id, Attempt.idempotency_key == key)
            .limit(1)
        )
        is not None
    )


def _ensure_open(session: Session, participation: Participation, now: datetime) -> None:
    """Rechaza escrituras en una participación cerrada; si cerró la semana, lo persiste."""
    state = state_of(participation, now)
    if state == "active":
        return
    if _persist_week_end(participation, now):
        session.commit()
    raise ParticipationClosedError(state)


def _persist_week_end(participation: Participation, now: datetime) -> bool:
    """Si la semana de Liga ya terminó, sus intentos en curso pasan a `abandoned`.

    La fecha de abandono es el fin de la semana (cuando dejó de admitir resultados), no la de esta
    escritura. Devuelve si cambió algo.
    """
    if state_of(participation, now) != "expired" or participation.closes_at is None:
        return False
    changed = False
    for attempt in participation.attempts:
        if attempt.status == "in_progress":
            attempt.status = "abandoned"
            attempt.abandoned_at = participation.closes_at
            changed = True
    return changed


def _complete_if_exhausted(participation: Participation, now: datetime) -> None:
    attempts = participation.attempts
    if len(attempts) >= participation.max_attempts and all(
        a.status != "in_progress" for a in attempts
    ):
        participation.completed_at = now


def _validate_result(participation: Participation, value: int) -> None:
    if participation.metric_kind == "time":
        if not MIN_TIME_RESULT_MS <= value <= MAX_TIME_RESULT_MS:
            raise ResultOutOfRangeError(MIN_TIME_RESULT_MS, MAX_TIME_RESULT_MS)
    elif not 0 <= value <= MAX_COUNT_RESULT:
        raise ResultOutOfRangeError(0, MAX_COUNT_RESULT)


def _better_of(participation: Participation, current: int | None, new: int) -> int:
    if current is None:
        return new
    return max(current, new) if participation.better == "higher" else min(current, new)
