# Módulo `notifications` · Feed de actividad y push

**Responsabilidad:** avisos sociales y competitivos de la Fase 7 (ADR 0008): el feed de la app
(funciona en Expo Go) y su envío por push con Expo Push API (solo en builds de desarrollo o
tienda).

| Archivo | Papel |
|---|---|
| `models.py` | `ActivityEvent` (entrada del feed y, a la vez, cola de push: patrón outbox) y `PushToken` (dispositivo → usuario). |
| `events.py` | API pública: `notify(...)` y los textos de cada tipo (`friend_request`, `friend_accepted`, `group_joined`, `group_invite`, `overtaken`, `record_beaten`). |
| `competitive.py` | `watch` antes de aplicar una validación y `announce` después: adelantamientos en el círculo y récords batidos entre amigos. |
| `push.py` | `PushClient` (protocolo), `ExpoPushClient` (HTTP) y `deliver_pending` (lotes ≤ 100, `FOR UPDATE SKIP LOCKED`). |
| `delivery.py` | `schedule_push`: envío tras la respuesta con `BackgroundTasks`; sin colas ni workers. |
| `service.py` / `router.py` | `GET /me/activity` (cursor keyset), `GET /me/activity/unread`, `POST /me/activity/read`, `POST /me/push-tokens`, `DELETE /me/push-tokens/{token}`. |

## Reglas
- **Outbox:** el aviso se inserta en la misma transacción que el hecho; si el envío falla, sigue en
  el feed y `app.scripts.send_notifications` lo reintenta (máx. 3 intentos). Un aviso con más de
  1 h sin enviar ya no se empuja (llegaría tarde).
- **Nada entre bloqueados** ni a uno mismo (`notify` lo filtra).
- **Adelantamiento** (círculo = amigos ∪ compañeros de grupo): antes `A ≤ X`, ahora `A > X` y
  `X > 0`, en la temporada de la participación validada. Solo los Retos de Liga mueven puntos.
- **Récord batido** (solo amigos): el nuevo récord de A supera el de X y el anterior no lo hacía.
- Los avisos nacen en la transición a `validated`; revalidar (idempotente) no los repite.
- **Dispositivos:** un token pertenece al último usuario que lo registró (sesión en ese móvil).
  `DeviceNotRegistered` en el ticket de Expo borra el token.
- `link` es una ruta de la app sin esquema (`/groups/{id}`, `/join/{código}`, `/users/{id}`, `/ranking?tab=friends`,
  `/challenges/{id}`, `/friends?tab=requests`): no depende del nombre de la marca.

```bash
uv run python -m app.scripts.send_notifications   # recoge lo pendiente (idempotente)
```

Configuración: `PUSH_NOTIFICATIONS_ENABLED` (por defecto `true`) y `EXPO_PUSH_ACCESS_TOKEN`
(opcional; solo con «Enhanced Security for Push Notifications» activado en Expo).

## Deuda conocida
- No se consultan los *receipts* de Expo (entrega real por APNs/FCM), solo los tickets.
- Sin preferencias por tipo de aviso ni horas de silencio: pendiente de decidir (#31).
- `BackgroundTasks` corre en el mismo proceso: si el volumen crece, un cron con el script basta
  antes de pensar en colas.
