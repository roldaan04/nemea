"""Lecturas del monedero, movimientos, logros y récords, y celebraciones (Fase 6).

Solo datos del usuario del token: ninguna función acepta el id de otro usuario desde HTTP.
"""

import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session

from app.modules.challenges.models import Challenge
from app.modules.economy.achievements import ACHIEVEMENTS
from app.modules.economy.errors import CelebrationNotFoundError
from app.modules.economy.ledger import LEGACY_LEAGUE_BONUS_ASSET, WALLET_ASSETS
from app.modules.economy.levels import progress_for
from app.modules.economy.models import Celebration, PersonalRecord, UserAchievement, Wallet
from app.modules.economy.pagination import MovementCursor, decode_cursor, encode_cursor
from app.modules.economy.policy import CURRENT_ECONOMY
from app.modules.economy.rewards import sync_weekly_coins
from app.modules.economy.schemas import (
    AchievementList,
    AchievementResponse,
    CelebrationList,
    CelebrationResponse,
    Movement,
    MovementPage,
    RecordList,
    RecordResponse,
    WalletResponse,
)
from app.modules.participations.models import Participation
from app.modules.participations.week import league_week
from app.modules.profiles.service import get_profile
from app.modules.ranking.models import LedgerEntry

VISIBLE_ASSETS = (*WALLET_ASSETS, LEGACY_LEAGUE_BONUS_ASSET)
CELEBRATIONS_LIMIT = 20


def get_wallet(
    session: Session, user_id: uuid.UUID, *, now: datetime, business_timezone: ZoneInfo
) -> WalletResponse:
    """Saldos y nivel. Antes abona las monedas semanales pendientes (R11 v2; hace commit).

    Raises:
        ProfileNotFoundError: el usuario no tiene perfil.
    """
    get_profile(session, user_id)
    if sync_weekly_coins(session, user_id, now=now, business_timezone=business_timezone):
        session.commit()
    wallet = session.get(Wallet, user_id, populate_existing=True)
    week = league_week(now, business_timezone)
    xp = wallet.xp if wallet is not None else 0
    progress = progress_for(xp)
    return WalletResponse(
        coins=wallet.coins if wallet is not None else 0,
        diamonds=wallet.diamonds if wallet is not None else 0,
        xp=xp,
        level=progress.level,
        level_xp=progress.level_xp,
        next_level_xp=progress.next_level_xp,
        weekly_coins=CURRENT_ECONOMY.weekly_coins,
        league_week_start=week.start,
        weekly_coins_next_at=week.ends_at,
    )


def list_movements(
    session: Session, user_id: uuid.UUID, *, limit: int, cursor: str | None
) -> MovementPage:
    """Movimientos del libro del usuario (sin puntos de ranking), los más recientes primero.

    Raises:
        InvalidMovementCursorError: cursor mal formado.
    """
    query = (
        select(LedgerEntry, Challenge.title)
        .outerjoin(Participation, Participation.id == LedgerEntry.participation_id)
        .outerjoin(Challenge, Challenge.id == Participation.challenge_id)
        .where(LedgerEntry.user_id == user_id, LedgerEntry.asset.in_(VISIBLE_ASSETS))
        .order_by(LedgerEntry.created_at.desc(), LedgerEntry.id.desc())
        .limit(limit + 1)
    )
    if cursor is not None:
        after = decode_cursor(cursor)
        query = query.where(
            tuple_(LedgerEntry.created_at, LedgerEntry.id) < (after.created_at, after.row_id)
        )
    rows = session.execute(query).all()
    page = rows[:limit]
    next_cursor = None
    if len(rows) > limit:
        last = page[-1][0]
        next_cursor = encode_cursor(MovementCursor(last.created_at, last.id))
    return MovementPage(
        items=[
            Movement(
                id=entry.id,
                asset=entry.asset,
                delta=entry.delta,
                reason=entry.reason,
                created_at=entry.created_at,
                challenge_title=title,
                season_id=entry.season_id,
            )
            for entry, title in page
        ],
        next_cursor=next_cursor,
    )


def list_achievements(session: Session, user_id: uuid.UUID) -> AchievementList:
    """Todos los logros del catálogo, con la fecha de desbloqueo de los propios (R25)."""
    unlocked = {
        row.achievement_key: row.unlocked_at
        for row in session.execute(
            select(UserAchievement.achievement_key, UserAchievement.unlocked_at).where(
                UserAchievement.user_id == user_id
            )
        )
    }
    return AchievementList(
        items=[
            AchievementResponse(
                key=a.key,
                title=a.title,
                description=a.description,
                reward_xp=a.reward_xp,
                unlocked_at=unlocked.get(a.key),
            )
            for a in ACHIEVEMENTS
        ]
    )


def list_records(session: Session, user_id: uuid.UUID) -> RecordList:
    """Récords personales por reto (R24), en el orden del catálogo."""
    rows = session.execute(
        select(PersonalRecord, Challenge)
        .join(Challenge, Challenge.id == PersonalRecord.challenge_id)
        .where(PersonalRecord.user_id == user_id)
        .order_by(Challenge.sort_order, Challenge.title)
    ).all()
    return RecordList(
        items=[
            RecordResponse(
                challenge_id=challenge.id,
                challenge_title=challenge.title,
                unit_label=challenge.unit_label,
                metric_kind=challenge.metric_kind or "count",
                best_value=record.best_value,
                achieved_at=record.achieved_at,
            )
            for record, challenge in rows
        ]
    )


def pending_celebrations(session: Session, user_id: uuid.UUID) -> CelebrationList:
    """Celebraciones aún no vistas, las más antiguas primero."""
    celebrations = session.scalars(
        select(Celebration)
        .where(Celebration.user_id == user_id, Celebration.seen_at.is_(None))
        .order_by(Celebration.created_at, Celebration.id)
        .limit(CELEBRATIONS_LIMIT)
    )
    return CelebrationList(
        items=[
            CelebrationResponse(id=c.id, kind=c.kind, payload=c.payload, created_at=c.created_at)
            for c in celebrations
        ]
    )


def mark_celebration_seen(
    session: Session, user_id: uuid.UUID, celebration_id: uuid.UUID, *, now: datetime
) -> None:
    """Marca una celebración como vista. Idempotente.

    Raises:
        CelebrationNotFoundError: no existe o es de otro usuario.
    """
    celebration = session.get(Celebration, celebration_id)
    if celebration is None or celebration.user_id != user_id:
        raise CelebrationNotFoundError
    if celebration.seen_at is None:
        celebration.seen_at = now
        session.commit()
