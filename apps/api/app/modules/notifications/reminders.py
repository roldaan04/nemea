"""Recordatorio de Liga del sábado (decisión #31, 2026-12-05).

El sábado desde las 18:00 (Madrid) se avisa a quien aún tiene huecos de Liga esa semana (R2: los
huecos no se acumulan). Uno por persona y semana: se filtra antes y el índice único parcial
`uq_activity_events_league_reminder` lo garantiza aunque el script corra dos veces a la vez.

Solo a quien tiene algún dispositivo registrado: el recordatorio solo sirve como push y no
queremos llenar el feed de cuentas inactivas.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.modules.notifications import events
from app.modules.notifications.models import ActivityEvent, PushToken
from app.modules.notifications.policy import reminder_due
from app.modules.participations.models import Participation
from app.modules.participations.policy import LEAGUE_SLOTS_PER_WEEK
from app.modules.participations.week import league_week


def send_league_reminders(session: Session, *, now: datetime, business_timezone: ZoneInfo) -> int:
    """Crea los recordatorios que tocan (feed + push pendiente) y hace commit. Idempotente.

    Returns:
        Cuántos recordatorios se han creado (0 si aún no es la hora).
    """
    if not reminder_due(now):
        return 0
    week = league_week(now, business_timezone).start
    week_key = week.isoformat()
    used = (
        select(func.count())
        .where(
            Participation.user_id == PushToken.user_id,
            Participation.mode == "league",
            Participation.league_week_start == week,
        )
        .correlate(PushToken)
        .scalar_subquery()
    )
    already = (
        select(ActivityEvent.id)
        .where(
            and_(
                ActivityEvent.user_id == PushToken.user_id,
                ActivityEvent.kind == events.KIND_LEAGUE_REMINDER,
                ActivityEvent.payload["week"].astext == week_key,
            )
        )
        .correlate(PushToken)
        .exists()
    )
    rows = session.execute(
        select(PushToken.user_id, used.label("used"))
        .where(~already)
        .group_by(PushToken.user_id)
        .order_by(PushToken.user_id)
    ).all()
    created = 0
    for user_id, slots_used in rows:
        left = LEAGUE_SLOTS_PER_WEEK - int(slots_used)
        if left <= 0:
            continue
        notice = events.league_reminder(week=week_key, slots_left=left)
        events.notify(session, user_id, notice, actor_id=None, now=now)
        created += 1
    session.commit()
    return created
