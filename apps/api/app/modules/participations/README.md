# Módulo `participations` · Liga semanal y participaciones

**Responsabilidad:** elegir un reto como Liga o Libre, los huecos de Liga de la semana, la
disponibilidad de cada reto para el usuario, «Mis retos» y los intentos (resultado manual y
provisional hasta la Fase 4). Decisiones de diseño: ADR 0004 y ADR 0003 §7.

| Archivo | Papel |
|---|---|
| `week.py` | `league_week(now, zona)`: **única** función que calcula semanas (lunes 00:00 Madrid, en UTC). |
| `policy.py` | 3 huecos por semana (R2), cotas técnicas del resultado manual y formato de `Idempotency-Key`. |
| `models.py` | `Participation`, `Attempt`, `state_of` y `attempt_status_of` (estados derivados). |
| `service.py` | Participaciones, semana y disponibilidad; toma `lock_user` antes de escribir. |
| `attempts.py` | Empezar, registrar y abandonar intentos; completado y cierre de semana. |
| `pagination.py` | Cursor de «Mis retos» `(created_at, id)` descendente, ligado al filtro `state`. |
| `schemas.py`, `errors.py`, `router.py` | Contrato HTTP y errores de dominio. |

## Endpoints
- `GET /league/week`: huecos de la semana, cuántos están usados y cuándo se reinician.
- `GET /challenges/{id}/availability`: qué puede hacer el usuario con el reto, con el motivo, y
  sus participaciones abiertas (para «Continuar»).
- `POST /participations` (`Idempotency-Key` obligatoria): misma clave y mismo contenido devuelve
  la misma participación (201); misma clave con otro contenido, 409 `idempotency_key_reused`.
- `GET /participations?state=active|finished` y `GET /participations/{id}`: solo las propias,
  con sus intentos, `attempts_used` y `attempt_in_progress_id` (para «Continuar intento»).
- `POST /participations/{id}/attempts` (`Idempotency-Key`): empieza el intento N (hora del servidor).
- `POST /attempts/{id}/video-upload` `{content_type}`: URL firmada (PUT) al bucket privado,
  ruta `{user_id}/{attempt_id}.mp4|mov`; se puede pedir de nuevo para reintentar.
- `POST /attempts/{id}/result` `{value, video}`: la API comprueba el vídeo en Storage (existe,
  tamaño ≤ `ATTEMPT_VIDEO_MAX_BYTES`, tipo) y el intento queda pendiente de validar (`review`).
- `POST /attempts/{id}/recording`: la app lo llama justo antes de grabar; desde ahí el intento cuenta. Subir el vídeo y registrar el resultado lo exigen (`recording_not_started`).
- `POST /attempts/{id}/abandon`: sale sin resultado. Sin grabar aún, el intento se borra y no cuenta (repetir da 404); grabando o ya grabado, queda `abandoned` y cuenta como gastado.

## Reglas que aplica (tests en `tests/rules/`)
- **R1** modalidad fija; **R1b** Liga solo en retos elegibles.
- **R2** 3 huecos por semana (CHECK `slot BETWEEN 1 AND 3`, únicas por hueco).
- **R3 + #2**: el hueco se gasta al confirmar y no se devuelve; sin intentos, se pierde al acabar la semana.
- **R4 + #1**: semana de lunes 00:00 a lunes 00:00 en Madrid, también con cambio de hora.
- **R5 + #10**: Libres ilimitados y sin huecos, pero solo uno abierto por reto (índice único parcial).
- **ADR 0003 §7**: la participación copia `max_attempts`, `metric_kind` y `better` del reto (R6).
- **R7**: tope de intentos, sin vía para ampliarlo; un intento cuenta como gastado desde que empieza a grabarse (antes, salir lo libera; 2026-12-05).
- **R9 + #3**: `best_result` es el mejor resultado **validado** (máximo o mínimo según
  `better`). Lo recalcula `review` al validar.
- **R8**: punto de enganche comentado en `start_attempt` (anuncios en la Fase 8).

## Estado (sin columna)
`state_of` deriva el estado de `completed_at` y `closes_at`. Los filtros SQL usan la misma
definición (`_is_active`), así que lectura y filtros nunca se contradicen:
`completed` (intentos agotados) · `expired` (Liga cuya semana terminó) · `active`.
`completed_at` lo fija la transacción que cierra el último intento posible. Un intento en curso de
una Liga cerrada se lee como `abandoned` y la siguiente escritura lo persiste (ADR 0004 §3–4).

## Concurrencia y retos retirados
- **Orden de bloqueo:** `lock_user` (el mismo que crear perfil y borrar la cuenta) y después el reto
  con `FOR SHARE`. La sincronización del catálogo bloquea los retos con `FOR UPDATE` y no toma
  cerrojos de usuario, así que no hay ciclos.
- **Borrar la cuenta** borra las participaciones e intentos en cascada (FK a `profiles`) y
  todos los vídeos de `{user_id}/` en Storage, antes de confirmar.
- **Retos archivados o en borrador:** no admiten participaciones nuevas (404 al crear;
  `challenge_unavailable` en disponibilidad), pero las abiertas se pueden terminar.

## Aislamiento
Todas las consultas filtran por el `user_id` del token. La participación de otro usuario responde
404, igual que una inexistente, y ninguna respuesta incluye datos de otros.

## Dependencias
`app.core.locks`, `app.core.auth`, `challenges` (modelo, para la FK y la copia de parámetros) y
`profiles` (`get_profile`).
