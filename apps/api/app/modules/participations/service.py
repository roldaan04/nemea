"""Casos de uso de Liga y participaciones. No conoce HTTP.

Orden de bloqueo: toda escritura toma primero `lock_user` (el mismo cerrojo que crear perfil y
borrar la cuenta) y después solo toca filas del mismo usuario. Así las comprobaciones (huecos
libres, Libre abierta, idempotencia) y la inserción son atómicas por usuario, y la BD respalda las
invariantes con sus restricciones únicas.

Aislamiento: todas las consultas filtran por el `user_id` del token. La participación de otro
usuario no existe para quien pregunta (404).
"""

import uuid
from datetime import datetime
from typing import Final
from zoneinfo import ZoneInfo

from sqlalchemy import ColumnElement, Select, and_, not_, or_, select, tuple_
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.locks import lock_user
from app.modules.challenges.errors import ChallengeNotFoundError
from app.modules.challenges.models import Challenge
from app.modules.economy.ledger import Ledger
from app.modules.economy.models import Wallet
from app.modules.economy.rewards import charge_entry, sync_weekly_coins
from app.modules.participations.errors import (
    ChallengeNotLeagueEligibleError,
    FreeParticipationActiveError,
    IdempotencyKeyReusedError,
    LeagueChallengeAlreadyUsedError,
    LeagueSlotsExhaustedError,
    ParticipationNotFoundError,
)
from app.modules.participations.models import Participation, attempt_status_of, state_of
from app.modules.participations.pagination import (
    ParticipationCursor,
    decode_cursor,
    encode_cursor,
)
from app.modules.participations.policy import LEAGUE_SLOTS_PER_WEEK
from app.modules.participations.schemas import (
    AttemptResponse,
    ChallengeAvailability,
    LeagueSlot,
    LeagueWeekResponse,
    ModeAvailability,
    ParticipationChallenge,
    ParticipationCreate,
    ParticipationPage,
    ParticipationResponse,
)
from app.modules.participations.week import LeagueWeek, league_week
from app.modules.profiles.service import get_profile

StateFilter = str | None
ACTIVE: Final = "active"
FINISHED: Final = "finished"


def create_participation(
    session: Session,
    user_id: uuid.UUID,
    data: ParticipationCreate,
    idempotency_key: str,
    *,
    now: datetime,
    business_timezone: ZoneInfo,
) -> Participation:
    """Elige un reto como Liga o Libre. Idempotente por `idempotency_key`.

    Liga (decisión #2): el hueco se gasta aquí, al confirmar, y no se devuelve (R3).

    Raises:
        ProfileNotFoundError: el usuario no tiene perfil (o borró su cuenta).
        IdempotencyKeyReusedError: la clave ya se usó con otro reto o modo.
        ChallengeNotFoundError: el reto no existe o no está publicado.
        ChallengeNotLeagueEligibleError: Liga en un reto «Solo libre» (R1b).
        LeagueChallengeAlreadyUsedError: ese reto ya es de Liga esta semana.
        LeagueSlotsExhaustedError: los 3 huecos de la semana están usados (R2).
        FreeParticipationActiveError: ya hay una Libre abierta de ese reto (#10).
        InsufficientCoinsError: Libre sin monedas suficientes (R13).
    """
    lock_user(session, user_id)
    get_profile(session, user_id)

    replay = session.scalar(_owned(user_id).where(Participation.idempotency_key == idempotency_key))
    if replay is not None:
        if replay.challenge_id != data.challenge_id or replay.mode != data.mode:
            raise IdempotencyKeyReusedError
        return replay

    # FOR SHARE (después del cerrojo de usuario): la sincronización del catálogo no puede cambiar
    # los campos competitivos de este reto mientras se copia (ADR 0003 §7).
    challenge = session.get(Challenge, data.challenge_id, with_for_update={"read": True})
    if challenge is None or challenge.status != "published":
        raise ChallengeNotFoundError

    participation = Participation(
        id=uuid.uuid4(),
        user_id=user_id,
        challenge_id=challenge.id,
        mode=data.mode,
        # ADR 0003 §7: la participación copia los parámetros competitivos del reto.
        max_attempts=challenge.max_attempts,
        metric_kind=challenge.metric_kind,
        better=challenge.better,
        idempotency_key=idempotency_key,
        # Reloj del servidor, como `started_at`: decide la temporada (R20) y el orden de
        # «Mis retos».
        created_at=now,
    )
    week = league_week(now, business_timezone)
    if data.mode == "league":
        participation.league_week_start = week.start
        participation.closes_at = week.ends_at
        participation.slot = _claim_slot(session, user_id, challenge, week)
    else:
        _ensure_no_open_free(session, user_id, challenge.id, now)

    # La entrada se cobra de las monedas en la misma transacción (Liga y Libre, ADR 0009), después
    # de abonar las monedas semanales pendientes. Se comprueba antes de insertar: sin monedas no se
    # crea nada.
    sync_weekly_coins(session, user_id, now=now, business_timezone=business_timezone)
    ledger = Ledger()
    charge_entry(session, ledger, participation, challenge)
    session.add(participation)
    session.flush()
    ledger.flush(session, now=now)
    session.commit()
    # Relee con el reto cargado.
    return get_participation(session, user_id, participation.id)


def get_league_week(
    session: Session,
    user_id: uuid.UUID,
    *,
    now: datetime,
    business_timezone: ZoneInfo,
    media_url: str,
) -> LeagueWeekResponse:
    """Huecos de Liga de la semana actual (R2, R4)."""
    week = league_week(now, business_timezone)
    by_slot = {p.slot: p for p in _league_participations(session, user_id, week)}
    return LeagueWeekResponse(
        week_start=week.start,
        starts_at=week.starts_at,
        resets_at=week.ends_at,
        slots_total=LEAGUE_SLOTS_PER_WEEK,
        slots_used=len(by_slot),
        slots=[
            LeagueSlot(
                slot=slot,
                participation=to_response(by_slot[slot], now, media_url)
                if slot in by_slot
                else None,
            )
            for slot in range(1, LEAGUE_SLOTS_PER_WEEK + 1)
        ],
    )


def get_availability(
    session: Session,
    user_id: uuid.UUID,
    challenge_id: uuid.UUID,
    *,
    now: datetime,
    business_timezone: ZoneInfo,
    media_url: str,
) -> ChallengeAvailability:
    """Qué puede hacer el usuario con un reto ahora mismo.

    Un reto archivado o en borrador no admite participaciones nuevas (`challenge_unavailable`),
    pero las abiertas se pueden terminar y aparecen en `open_participations`.

    Raises:
        ChallengeNotFoundError: el reto no existe.
    """
    challenge = session.get(Challenge, challenge_id)
    if challenge is None:
        raise ChallengeNotFoundError
    week = league_week(now, business_timezone)
    league_this_week = _league_participations(session, user_id, week)
    open_free = session.scalar(_open_free_query(user_id, challenge_id, now))
    used_here = next((p for p in league_this_week if p.challenge_id == challenge_id), None)

    open_participations = [
        p for p in (used_here, open_free) if p is not None and state_of(p, now) == ACTIVE
    ]
    if sync_weekly_coins(session, user_id, now=now, business_timezone=business_timezone):
        session.commit()
    wallet = session.get(Wallet, user_id, populate_existing=True)
    coins = wallet.coins if wallet is not None else 0
    return ChallengeAvailability(
        challenge_id=challenge_id,
        league=_league_availability(challenge, used_here, len(league_this_week), coins),
        free=_free_availability(challenge, open_free, coins),
        entry_cost_coins=challenge.entry_cost_coins or 0,
        coins=coins,
        league_slots_used=len(league_this_week),
        league_slots_total=LEAGUE_SLOTS_PER_WEEK,
        league_resets_at=week.ends_at,
        open_participations=[to_response(p, now, media_url) for p in open_participations],
    )


def list_participations(
    session: Session,
    user_id: uuid.UUID,
    *,
    state_filter: StateFilter,
    limit: int,
    cursor: str | None,
    now: datetime,
    media_url: str,
) -> ParticipationPage:
    """«Mis retos»: participaciones propias, las más recientes primero, paginadas.

    Raises:
        InvalidParticipationCursorError: cursor mal formado o creado con otro filtro.
    """
    query = _owned(user_id).order_by(Participation.created_at.desc(), Participation.id.desc())
    if state_filter == ACTIVE:
        query = query.where(_is_active(now))
    elif state_filter == FINISHED:
        query = query.where(not_(_is_active(now)))
    if cursor is not None:
        after = decode_cursor(cursor, state_filter=state_filter)
        query = query.where(
            tuple_(Participation.created_at, Participation.id)
            < (after.created_at, after.participation_id)
        )
    rows = list(session.scalars(query.limit(limit + 1)))
    page, has_more = rows[:limit], len(rows) > limit
    next_cursor = None
    if has_more:
        last = page[-1]
        next_cursor = encode_cursor(ParticipationCursor(last.created_at, last.id, state_filter))
    return ParticipationPage(
        items=[to_response(p, now, media_url) for p in page], next_cursor=next_cursor
    )


def get_participation(
    session: Session, user_id: uuid.UUID, participation_id: uuid.UUID
) -> Participation:
    """Participación propia. La de otro usuario responde igual que una inexistente (404).

    `populate_existing`: siempre refleja la BD aunque la participación ya esté en la sesión.
    Regresión (Fase 4): tras añadir un intento y confirmar (la sesión no caduca objetos al
    confirmar), la relectura devolvía la lista de intentos antigua, sin el nuevo.
    """
    participation = session.scalar(
        _owned(user_id)
        .where(Participation.id == participation_id)
        .execution_options(populate_existing=True)
    )
    if participation is None:
        raise ParticipationNotFoundError
    return participation


def to_response(
    participation: Participation, now: datetime, media_url: str
) -> ParticipationResponse:
    challenge = participation.challenge
    return ParticipationResponse(
        id=participation.id,
        challenge=ParticipationChallenge(
            id=challenge.id,
            slug=challenge.slug,
            title=challenge.title,
            unit_label=challenge.unit_label,
            image_url=f"{media_url}/{challenge.image_path}" if challenge.image_path else None,
        ),
        mode="league" if participation.mode == "league" else "free",
        state=state_of(participation, now),
        league_week_start=participation.league_week_start,
        slot=participation.slot,
        closes_at=participation.closes_at,
        max_attempts=participation.max_attempts,
        metric_kind=participation.metric_kind,
        better="higher" if participation.better == "higher" else "lower",
        best_result=participation.best_result,
        league_points=participation.score.points if participation.score else None,
        league_rank=participation.score.rank if participation.score else None,
        league_field_size=participation.score.field_size if participation.score else None,
        xp_earned=_xp_earned(participation),
        diamonds_earned=participation.reward.diamonds if participation.reward else 0,
        rewards_settle_at=participation.reward.settles_at if participation.reward else None,
        rewards_settled=bool(participation.reward and participation.reward.settled_at),
        created_at=participation.created_at,
        completed_at=participation.completed_at,
        attempts=[
            AttemptResponse(
                id=attempt.id,
                number=attempt.number,
                status=attempt_status_of(attempt, participation, now),
                result_value=attempt.result_value,
                started_at=attempt.started_at,
                submitted_at=attempt.submitted_at,
                abandoned_at=attempt.abandoned_at,
                recording_started_at=attempt.recording_started_at,
                has_video=attempt.video_path is not None,
                video_duration_ms=attempt.video_duration_ms,
                validation_status=attempt.validation_status,
                validated_value=attempt.validated_value,
                rejection_reason=attempt.rejection_reason,
                reviewed_at=attempt.reviewed_at,
            )
            for attempt in participation.attempts
        ],
        attempts_used=len(participation.attempts),
        attempt_in_progress_id=next(
            (
                attempt.id
                for attempt in participation.attempts
                if attempt_status_of(attempt, participation, now) == "in_progress"
            ),
            None,
        ),
    )


def _owned(user_id: uuid.UUID) -> Select[Participation]:
    return (
        select(Participation)
        .where(Participation.user_id == user_id)
        .options(
            joinedload(Participation.challenge),
            selectinload(Participation.attempts),
            selectinload(Participation.score),
            selectinload(Participation.reward),
        )
    )


def _xp_earned(participation: Participation) -> int:
    reward = participation.reward
    return reward.xp_base + reward.xp_position if reward is not None else 0


def _is_active(now: datetime) -> ColumnElement[bool]:
    """Misma definición que `state_of(...) == "active"`, en SQL (ADR 0004)."""
    return and_(
        Participation.completed_at.is_(None),
        or_(Participation.closes_at.is_(None), Participation.closes_at > now),
    )


def _league_participations(
    session: Session, user_id: uuid.UUID, week: LeagueWeek
) -> list[Participation]:
    return list(
        session.scalars(
            _owned(user_id)
            .where(Participation.mode == "league", Participation.league_week_start == week.start)
            .order_by(Participation.slot)
        )
    )


def _open_free_query(
    user_id: uuid.UUID, challenge_id: uuid.UUID, now: datetime
) -> Select[Participation]:
    return _owned(user_id).where(
        Participation.mode == "free",
        Participation.challenge_id == challenge_id,
        _is_active(now),
    )


def _claim_slot(
    session: Session, user_id: uuid.UUID, challenge: Challenge, week: LeagueWeek
) -> int:
    """Primer hueco libre de la semana. Se llama con `lock_user` tomado."""
    if not challenge.league_eligible:
        raise ChallengeNotLeagueEligibleError
    used = _league_participations(session, user_id, week)
    same_challenge = next((p for p in used if p.challenge_id == challenge.id), None)
    if same_challenge is not None:
        raise LeagueChallengeAlreadyUsedError(same_challenge.id)
    taken = {p.slot for p in used}
    free_slots = [s for s in range(1, LEAGUE_SLOTS_PER_WEEK + 1) if s not in taken]
    if not free_slots:
        raise LeagueSlotsExhaustedError(week.ends_at)
    return free_slots[0]


def _ensure_no_open_free(
    session: Session, user_id: uuid.UUID, challenge_id: uuid.UUID, now: datetime
) -> None:
    open_free = session.scalar(_open_free_query(user_id, challenge_id, now))
    if open_free is not None:
        raise FreeParticipationActiveError(open_free.id)


def _league_availability(
    challenge: Challenge, used_here: Participation | None, slots_used: int, coins: int
) -> ModeAvailability:
    reason: str | None = None
    if challenge.status != "published":
        reason = "challenge_unavailable"
    elif not challenge.league_eligible:
        reason = "not_eligible"
    elif used_here is not None:
        reason = "already_used_this_week"
    elif slots_used >= LEAGUE_SLOTS_PER_WEEK:
        reason = "slots_exhausted"
    elif coins < (challenge.entry_cost_coins or 0):
        reason = "insufficient_coins"
    return ModeAvailability(available=reason is None, reason=reason)


def _free_availability(
    challenge: Challenge, open_free: Participation | None, coins: int
) -> ModeAvailability:
    if challenge.status != "published":
        return ModeAvailability(available=False, reason="challenge_unavailable")
    if open_free is not None:
        return ModeAvailability(available=False, reason="participation_active")
    if coins < (challenge.entry_cost_coins or 0):
        return ModeAvailability(available=False, reason="insufficient_coins")
    return ModeAvailability(available=True, reason=None)
