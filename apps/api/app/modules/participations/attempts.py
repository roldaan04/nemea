"""Casos de uso de los intentos (Fase 3: resultado manual y provisional).

Ciclo de vida (ADR 0004):
- `start_attempt` crea el intento N (`in_progress`) con la hora del servidor.
- `start_recording` lo marca justo antes de que la cámara grabe: desde ahí cuenta como gastado
  (antitrampas). Abandonar ANTES libera el intento (se borra, como si no se hubiera empezado), por
  si se entra sin querer (decisión del 2026-12-05). La API no ve la cámara: una app manipulada
  podría marcar tarde; es el mismo límite que el resto del antitrampas (ADR 0005).
- `request_video_upload` (exige la marca de grabación) firma la subida directa del vídeo a
  Storage (bucket privado, Fase 4).
- `submit_result` lo cierra con resultado y vídeo (`submitted`, validación `pending`);
  `abandon_attempt`, sin él (`abandoned`).
- La validación (`app.modules.review`) acepta o rechaza; solo lo validado cuenta (R9).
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
from app.core.supabase_storage import SupabaseStorage
from app.modules.participations.errors import (
    AttemptInProgressError,
    AttemptLimitReachedError,
    AttemptNotFoundError,
    AttemptNotInProgressError,
    IdempotencyKeyReusedError,
    ParticipationClosedError,
    RecordingNotStartedError,
    ResultOutOfRangeError,
    VideoDurationOutOfRangeError,
    VideoMissingError,
    VideoTooLargeError,
    VideoTypeNotAllowedError,
)
from app.modules.participations.models import Attempt, Participation, state_of
from app.modules.participations.policy import (
    MAX_COUNT_RESULT,
    MAX_TIME_RESULT_MS,
    MAX_VIDEO_DURATION_MS,
    MIN_TIME_RESULT_MS,
    MIN_VIDEO_DURATION_MS,
    SIGNED_UPLOAD_TTL_SECONDS,
    VIDEO_EXTENSIONS,
    video_path,
)
from app.modules.participations.schemas import VideoConfirmation, VideoUploadResponse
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


def start_recording(
    session: Session, user_id: uuid.UUID, attempt_id: uuid.UUID, *, now: datetime
) -> Participation:
    """Marca que la cámara va a empezar a grabar: desde ahora el intento cuenta. Idempotente.

    La app solo arranca la cámara si esta llamada responde bien.

    Raises:
        AttemptNotFoundError, ParticipationClosedError, AttemptNotInProgressError.
    """
    lock_user(session, user_id)
    participation, attempt = _load_attempt(session, user_id, attempt_id)
    _ensure_open(session, participation, now)
    if attempt.status != "in_progress":
        raise AttemptNotInProgressError(attempt.status)
    if attempt.recording_started_at is None:
        attempt.recording_started_at = now
        session.commit()
    return get_participation(session, user_id, participation.id)


def request_video_upload(
    session: Session,
    user_id: uuid.UUID,
    attempt_id: uuid.UUID,
    content_type: str,
    *,
    now: datetime,
    storage: SupabaseStorage,
    max_bytes: int,
) -> VideoUploadResponse:
    """URL firmada para subir el vídeo del intento en curso directamente a Storage (Fase 4).

    Se puede pedir varias veces (reintentos de subida): la ruta es siempre la misma y se sobrescribe
    mientras el intento siga en curso.

    Raises:
        AttemptNotFoundError, ParticipationClosedError, AttemptNotInProgressError.
        StorageUnavailableError: Storage no responde.
    """
    lock_user(session, user_id)
    participation, attempt = _load_attempt(session, user_id, attempt_id)
    _ensure_open(session, participation, now)
    if attempt.status != "in_progress":
        raise AttemptNotInProgressError(attempt.status)
    if attempt.recording_started_at is None:
        raise RecordingNotStartedError
    signed = storage.create_signed_upload(video_path(user_id, attempt.id, content_type))
    return VideoUploadResponse(
        upload_url=signed.url,
        headers={"content-type": content_type, "x-upsert": "true"},
        max_bytes=max_bytes,
        expires_in_seconds=SIGNED_UPLOAD_TTL_SECONDS,
    )


def submit_result(
    session: Session,
    user_id: uuid.UUID,
    attempt_id: uuid.UUID,
    value: int,
    video: VideoConfirmation,
    *,
    now: datetime,
    storage: SupabaseStorage,
    max_bytes: int,
) -> Participation:
    """Registra el resultado declarado con su vídeo ya subido; el intento queda por validar.

    La API comprueba en Storage que el vídeo existe en la ruta del intento, su tamaño y su tipo. La
    duración la declara la app y la confirma el revisor. Repetir la misma llamada (mismo valor)
    devuelve el mismo estado; con otro valor, 409.

    Raises:
        AttemptNotFoundError: no existe o es de otro usuario.
        ParticipationClosedError: la semana de Liga terminó (el intento queda abandonado).
        AttemptNotInProgressError: el intento ya estaba cerrado.
        ResultOutOfRangeError, VideoDurationOutOfRangeError: valores fuera de las cotas técnicas.
        VideoMissingError, VideoTooLargeError, VideoTypeNotAllowedError: el vídeo no es válido.
        RecordingNotStartedError: no se marcó el inicio de la grabación.
        StorageUnavailableError: Storage no responde.
    """
    lock_user(session, user_id)
    participation, attempt = _load_attempt(session, user_id, attempt_id)
    if attempt.status == "submitted" and attempt.result_value == value:
        return participation
    _ensure_open(session, participation, now)
    if attempt.status != "in_progress":
        raise AttemptNotInProgressError(attempt.status)
    if attempt.recording_started_at is None:
        raise RecordingNotStartedError
    _validate_result(participation, value)
    if not MIN_VIDEO_DURATION_MS <= video.duration_ms <= MAX_VIDEO_DURATION_MS:
        raise VideoDurationOutOfRangeError(MIN_VIDEO_DURATION_MS, MAX_VIDEO_DURATION_MS)
    path = video_path(user_id, attempt.id, video.content_type)
    stored = storage.get_object(path)
    if stored is None:
        raise VideoMissingError
    if stored.size_bytes > max_bytes:
        raise VideoTooLargeError(max_bytes)
    if stored.content_type is not None and stored.content_type != video.content_type:
        raise VideoTypeNotAllowedError(sorted(VIDEO_EXTENSIONS))

    attempt.status = "submitted"
    attempt.result_value = value
    attempt.submitted_at = now
    attempt.video_path = path
    attempt.video_content_type = video.content_type
    attempt.video_size_bytes = stored.size_bytes
    attempt.video_duration_ms = video.duration_ms
    # Fase 4: queda pendiente de validar. El mejor resultado (R9) solo cambia al validarse.
    attempt.validation_status = "pending"
    _complete_if_exhausted(participation, now)
    session.commit()
    return get_participation(session, user_id, participation.id)


def abandon_attempt(
    session: Session, user_id: uuid.UUID, attempt_id: uuid.UUID, *, now: datetime
) -> Participation:
    """Sale del intento en curso sin resultado. Idempotente.

    - Sin grabación empezada: el intento se libera (se borra y no cuenta; el siguiente vuelve a
      ser el mismo número). Repetir la llamada da `AttemptNotFoundError`: la app lo trata como
      hecho.
    - Con grabación empezada: queda `abandoned` y cuenta como gastado.

    Raises:
        AttemptNotFoundError: no existe, es de otro usuario o ya se liberó.
        AttemptNotInProgressError: el intento ya tenía resultado.
    """
    lock_user(session, user_id)
    participation, attempt = _load_attempt(session, user_id, attempt_id)
    if _persist_week_end(participation, now) or attempt.status == "abandoned":
        session.commit()
        return get_participation(session, user_id, participation.id)
    if attempt.status != "in_progress":
        raise AttemptNotInProgressError(attempt.status)

    if attempt.recording_started_at is None:
        # Es siempre el último intento (como mucho uno en curso): la numeración sigue contigua.
        session.delete(attempt)
        session.commit()
        return get_participation(session, user_id, participation.id)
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


def validate_result_bounds(participation: Participation, value: int) -> None:
    """Cotas técnicas del resultado (también las usa el revisor al corregir un valor)."""
    _validate_result(participation, value)
