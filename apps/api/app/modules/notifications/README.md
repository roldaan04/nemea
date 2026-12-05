# Módulo `notifications` · Feed de actividad y push

**Responsabilidad:** avisos sociales y competitivos de la Fase 7 (ADR 0008), de revisión,
recordatorio de Liga y logros (decisión #31, ADR 0013): el feed de la app
(funciona en Expo Go) y su envío por push con Expo Push API (solo en builds de desarrollo o
tienda).

| Archivo | Papel |
|---|---|
| `models.py` | `ActivityEvent` (entrada del feed y, a la vez, cola de push: patrón outbox; `push_after` para las horas de silencio), `PushToken` (dispositivo → usuario) y `NotificationPreferences` (migración 0013). |
| `events.py` | API pública: `notify(...)`, `format_result(...)` y los textos de cada tipo (`friend_request`, `friend_accepted`, `group_joined`, `group_invite`, `overtaken`, `record_beaten`, `attempt_validated`, `attempt_rejected`, `league_reminder`, `achievement_unlocked`). |
| `policy.py` | Categoría de cada tipo, horas de silencio (22:00–9:00, Madrid) y hora del recordatorio (sábado 18:00). |
| `reminders.py` | `send_league_reminders`: recordatorio del sábado a quien aún tiene huecos de Liga. |
| `competitive.py` | `watch` antes de aplicar una validación y `announce` después: adelantamientos en el círculo y récords batidos entre amigos. |
| `push.py` | `PushClient` (protocolo), `ExpoPushClient` (HTTP) y `deliver_pending` (lotes ≤ 100, `FOR UPDATE SKIP LOCKED`). |
| `delivery.py` | `schedule_push`: envío tras la respuesta con `BackgroundTasks`; sin colas ni workers. |
| `service.py` / `router.py` | `GET /me/activity` (cursor keyset), `GET /me/activity/unread`, `POST /me/activity/read`, `POST /me/push-tokens`, `DELETE /me/push-tokens/{token}`, `GET`/`PUT /me/notification-preferences`. |

## Reglas
- **Outbox:** el aviso se inserta en la misma transacción que el hecho; si el envío falla, sigue en
  el feed y `app.scripts.send_notifications` lo reintenta (máx. 3 intentos). Un aviso con más de
  1 h sin enviar ya no se empuja (llegaría tarde).
- **Nada entre bloqueados** ni a uno mismo (`notify` lo filtra).
- **Preferencias (#31):** cada tipo pertenece a una categoría (social, validaciones,
  recordatorios, ranking, logros). Silenciar una categoría solo quita el push (`skipped`): el feed
  recibe siempre todo. Sin fila guardada, todo activado.
- **Horas de silencio (#31, activables):** un push que nace entre las 22:00 y las 9:00 (Madrid)
  se aplaza con `push_after` a las 9:00. La antigüedad máxima (1 h) cuenta desde `push_after`.
- **Revisión:** validar avisa «Intento validado» (con puesto y puntos actuales si es de Liga) y
  cada logro nuevo («Logro desbloqueado»); rechazar avisa «Intento no validado» con el motivo.
  Revalidar o re-rechazar (idempotente) no repite avisos.
- **Recordatorio de Liga:** desde el sábado a las 18:00 (Madrid), a quien tiene algún dispositivo
  y huecos libres esa semana. Uno por persona y semana (índice único parcial
  `uq_activity_events_league_reminder`).
- **Adelantamiento** (círculo = amigos ∪ compañeros de grupo): antes `A ≤ X`, ahora `A > X` y
  `X > 0`, en la temporada de la participación validada. Solo los Retos de Liga mueven puntos.
- **Récord batido** (solo amigos): el nuevo récord de A supera el de X y el anterior no lo hacía.
- Los avisos nacen en la transición a `validated`; revalidar (idempotente) no los repite.
- **Dispositivos:** un token pertenece al último usuario que lo registró (sesión en ese móvil).
  `DeviceNotRegistered` en el ticket de Expo borra el token.
- `link` es una ruta de la app sin esquema (`/groups/{id}`, `/join/{código}`, `/users/{id}`, `/ranking?tab=friends`,
  `/challenges/{id}`, `/challenges?tab=league`, `/participations/{id}`, `/profile`,
  `/friends?tab=requests`): no depende del nombre de la marca. El móvil solo navega a rutas de
  su lista blanca (`features/social/links.ts`); las apps antiguas muestran los tipos nuevos con el
  icono genérico y, si no conocen la ruta, no navegan.

```bash
uv run python -m app.scripts.send_notifications   # recoge lo pendiente (idempotente)
uv run python -m app.scripts.send_reminders       # recordatorio de Liga del sábado (idempotente)
```

Configuración: `PUSH_NOTIFICATIONS_ENABLED` (por defecto `true`) y `EXPO_PUSH_ACCESS_TOKEN`
(opcional; solo con «Enhanced Security for Push Notifications» activado en Expo).

## Deuda conocida
- No se consultan los *receipts* de Expo (entrega real por APNs/FCM), solo los tickets.
- Las horas de silencio son fijas para todos (Madrid); sin zona horaria por usuario.
- El móvil repite el texto «de 22:00 a 9:00» (`features/notifications/preferences.ts`); si cambia
  `policy.py`, hay que cambiarlo allí (o exponerlo en `GET /rules`).
- `BackgroundTasks` corre en el mismo proceso: si el volumen crece, un cron con el script basta
  antes de pensar en colas.
