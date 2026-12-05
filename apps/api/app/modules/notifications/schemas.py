"""Contratos del feed de actividad y del registro de dispositivos para push."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

# Formato de los tokens de Expo: `ExponentPushToken[…]` (o `ExpoPushToken[…]`).
EXPO_DEVICE_PATTERN = r"^Expo(nent)?PushToken\[[A-Za-z0-9_\-]{10,180}\]$"


class ActivityActor(BaseModel):
    username: str
    display_name: str
    avatar_url: str | None


class ActivityItem(BaseModel):
    id: uuid.UUID
    kind: str = Field(
        description="`friend_request`, `friend_accepted`, `group_joined`, `overtaken` o "
        "`record_beaten`. Puede crecer: muestra `title`/`body` aunque no conozcas el tipo."
    )
    title: str
    body: str
    link: str = Field(description="Ruta de la app a la que navegar (sin esquema)")
    payload: dict[str, Any]
    actor: ActivityActor | None = Field(description="Nulo si quien lo provocó borró su cuenta")
    created_at: datetime
    read: bool


class ActivityPage(BaseModel):
    items: list[ActivityItem]
    next_cursor: str | None
    unread_count: int


class UnreadCount(BaseModel):
    unread_count: int


class PushTokenRegistration(BaseModel):
    token: str = Field(pattern=EXPO_DEVICE_PATTERN, max_length=200)
    platform: Literal["ios", "android"]


class NotificationPreferencesBody(BaseModel):
    """Qué avisos recibes por push (decisión #31). En la app siempre los ves todos."""

    social: bool = Field(description="Solicitudes de amistad, amigos nuevos y grupos")
    validations: bool = Field(description="Intentos validados o rechazados")
    reminders: bool = Field(description="Recordatorio del sábado si te quedan retos de Liga")
    ranking: bool = Field(description="Te han superado o han batido tu récord")
    achievements: bool = Field(description="Logros desbloqueados")
    quiet_hours: bool = Field(description="Sin push de 22:00 a 9:00 (hora de Madrid)")
