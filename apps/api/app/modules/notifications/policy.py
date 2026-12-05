"""Preferencias de avisos y horas de silencio (decisión #31, 2026-12-05): configuración versionada.

- Cada tipo de aviso pertenece a una categoría que el usuario puede silenciar **por push**. El
  feed de la app recibe siempre todo.
- Horas de silencio (activables): de 22:00 a 9:00 en hora de Madrid. Un push que nace en ese
  tramo se aplaza a las 9:00; no se pierde.
- Recordatorio de Liga: el sábado a las 18:00 (Madrid), si te quedan huecos esa semana. Uno por
  semana como mucho.
"""

from datetime import datetime, time, timedelta
from typing import Final, Literal
from zoneinfo import ZoneInfo

NotificationCategory = Literal["social", "validations", "reminders", "ranking", "achievements"]
CATEGORIES: Final[tuple[NotificationCategory, ...]] = (
    "social",
    "validations",
    "reminders",
    "ranking",
    "achievements",
)

KIND_CATEGORY: Final[dict[str, NotificationCategory]] = {
    "friend_request": "social",
    "friend_accepted": "social",
    "group_joined": "social",
    "group_invite": "social",
    "overtaken": "ranking",
    "record_beaten": "ranking",
    "attempt_validated": "validations",
    "attempt_rejected": "validations",
    "league_reminder": "reminders",
    "achievement_unlocked": "achievements",
}

QUIET_HOURS_TIMEZONE: Final = ZoneInfo("Europe/Madrid")
QUIET_HOURS_START: Final = time(22, 0)
QUIET_HOURS_END: Final = time(9, 0)

REMINDER_WEEKDAY: Final = 5  # sábado (lunes = 0)
REMINDER_TIME: Final = time(18, 0)


def category_of(kind: str) -> NotificationCategory | None:
    """Categoría de un tipo de aviso; nula para tipos sin preferencia (siempre se envían)."""
    return KIND_CATEGORY.get(kind)


def quiet_push_after(now: datetime) -> datetime | None:
    """Si `now` cae en las horas de silencio, el instante (UTC-aware) en que acaban; si no, nulo."""
    local = now.astimezone(QUIET_HOURS_TIMEZONE)
    if QUIET_HOURS_END <= local.time() < QUIET_HOURS_START:
        return None
    day = local.date() if local.time() < QUIET_HOURS_END else local.date() + timedelta(days=1)
    return datetime.combine(day, QUIET_HOURS_END, tzinfo=QUIET_HOURS_TIMEZONE)


def reminder_due(now: datetime) -> bool:
    """¿Ya es hora del recordatorio de esta semana? (sábado desde las 18:00 o domingo, Madrid)."""
    local = now.astimezone(QUIET_HOURS_TIMEZONE)
    if local.weekday() > REMINDER_WEEKDAY:
        return True
    return local.weekday() == REMINDER_WEEKDAY and local.time() >= REMINDER_TIME
