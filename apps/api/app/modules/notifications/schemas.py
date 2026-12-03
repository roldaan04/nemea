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
