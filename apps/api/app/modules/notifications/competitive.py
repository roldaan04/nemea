"""Avisos competitivos al validar un intento (Fase 7): «te han superado» y «han batido tu récord».

Se fotografía el estado ANTES de aplicar la validación (`watch`) y se compara DESPUÉS
(`announce`), dentro de la misma transacción de `review.validate_attempt`:

- **Adelantamiento** (círculo = amigos ∪ compañeros de grupo): A adelanta a X en la temporada si
  antes `A ≤ X` y ahora `A > X`, con `X > 0` (adelantar a quien aún no ha puntuado no es noticia).
  Solo cambian los puntos del grupo de Liga recalculado, así que solo sus miembros pueden adelantar.
- **Récord batido** (solo amigos): el nuevo récord de A en el reto supera el récord de X y el
  anterior de A no lo superaba.

Al detectarse en una transición (`pending` → `validated`), una revalidación idempotente no repite
avisos.
"""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.challenges.models import Challenge
from app.modules.economy.models import PersonalRecord
from app.modules.notifications import events
from app.modules.participations.models import Participation
from app.modules.profiles.models import Profile
from app.modules.ranking.models import ParticipationScore
from app.modules.social.circle import circles_of, friend_ids


@dataclass(slots=True)
class CompetitiveWatch:
    participation: Participation
    season_id: str | None
    contenders: set[uuid.UUID] = field(default_factory=set)
    circles: dict[uuid.UUID, set[uuid.UUID]] = field(default_factory=dict)
    totals_before: dict[uuid.UUID, int] = field(default_factory=dict)
    record_before: int | None = None
    friend_records: dict[uuid.UUID, int] = field(default_factory=dict)


def watch(
    session: Session, participation: Participation, season_id: str | None
) -> CompetitiveWatch:
    """Estado previo a la validación. `season_id` nulo = intento Libre (no mueve puntos)."""
    state = CompetitiveWatch(participation, season_id)
    if season_id is not None and participation.league_week_start is not None:
        state.contenders = set(
            session.scalars(
                select(Participation.user_id).where(
                    Participation.mode == "league",
                    Participation.challenge_id == participation.challenge_id,
                    Participation.league_week_start == participation.league_week_start,
                )
            )
        )
        state.circles = circles_of(session, state.contenders)
        watched = state.contenders.union(*state.circles.values())
        state.totals_before = _season_totals(session, season_id, watched)
    state.record_before = _record(session, participation.user_id, participation.challenge_id)
    friends = friend_ids(session, participation.user_id)
    if friends:
        state.friend_records = {
            row.user_id: row.best_value
            for row in session.execute(
                select(PersonalRecord.user_id, PersonalRecord.best_value).where(
                    PersonalRecord.challenge_id == participation.challenge_id,
                    PersonalRecord.user_id.in_(friends),
                )
            )
        }
    return state


def announce(session: Session, state: CompetitiveWatch, *, now: datetime) -> None:
    """Crea los avisos de lo que cambió desde `watch`. No hace commit."""
    usernames: dict[uuid.UUID, str] = {}
    if state.season_id is not None:
        _announce_overtakes(session, state, state.season_id, usernames, now)
    _announce_records(session, state, usernames, now)


def _announce_overtakes(
    session: Session,
    state: CompetitiveWatch,
    season_id: str,
    usernames: dict[uuid.UUID, str],
    now: datetime,
) -> None:
    after = _season_totals(session, season_id, state.totals_before.keys() | state.contenders)
    before = state.totals_before
    for actor in state.contenders:
        actor_before, actor_after = before.get(actor, 0), after.get(actor, 0)
        if actor_after <= actor_before:
            continue
        for rival in state.circles.get(actor, set()):
            rival_before, rival_after = before.get(rival, 0), after.get(rival, 0)
            if rival_before > 0 and actor_before <= rival_before and actor_after > rival_after:
                notice = events.overtaken(
                    _username(session, usernames, actor), season_id, actor_after - rival_after
                )
                events.notify(session, rival, notice, actor_id=actor, now=now)


def _announce_records(
    session: Session, state: CompetitiveWatch, usernames: dict[uuid.UUID, str], now: datetime
) -> None:
    participation = state.participation
    record = _record(session, participation.user_id, participation.challenge_id)
    if record is None or record == state.record_before or not state.friend_records:
        return
    higher = participation.better == "higher"

    def beats(mine: int | None, theirs: int) -> bool:
        if mine is None:
            return False
        return mine > theirs if higher else mine < theirs

    beaten = [
        (friend, theirs)
        for friend, theirs in state.friend_records.items()
        if beats(record, theirs) and not beats(state.record_before, theirs)
    ]
    if not beaten:
        return
    title = session.scalar(
        select(Challenge.title).where(Challenge.id == participation.challenge_id)
    )
    actor = participation.user_id
    for friend, theirs in beaten:
        notice = events.record_beaten(
            _username(session, usernames, actor),
            participation.challenge_id,
            title or "",
            value=record,
            yours=theirs,
        )
        events.notify(session, friend, notice, actor_id=actor, now=now)


def _season_totals(
    session: Session, season_id: str, user_ids: Iterable[uuid.UUID]
) -> dict[uuid.UUID, int]:
    ids = list(user_ids)
    if not ids:
        return {}
    return {
        user_id: int(points)
        for user_id, points in session.execute(
            select(ParticipationScore.user_id, func.sum(ParticipationScore.points))
            .where(ParticipationScore.season_id == season_id, ParticipationScore.user_id.in_(ids))
            .group_by(ParticipationScore.user_id)
        )
    }


def _record(session: Session, user_id: uuid.UUID, challenge_id: uuid.UUID) -> int | None:
    return session.scalar(
        select(PersonalRecord.best_value).where(
            PersonalRecord.user_id == user_id, PersonalRecord.challenge_id == challenge_id
        )
    )


def _username(session: Session, cache: dict[uuid.UUID, str], user_id: uuid.UUID) -> str:
    if user_id not in cache:
        cache[user_id] = session.scalar(select(Profile.username).where(Profile.id == user_id)) or ""
    return cache[user_id]
