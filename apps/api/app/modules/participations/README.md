# Módulo `participations` · Liga semanal y participaciones

**Responsabilidad:** elegir un reto como Liga o Libre, los huecos de Liga de la semana, la
disponibilidad de cada reto para el usuario y «Mis retos». Los intentos se añaden en el Bloque 2
de la Fase 3. Decisiones de diseño: ADR 0004 (en preparación) y ADR 0003 §7.

| Archivo | Papel |
|---|---|
| `week.py` | `league_week(now, zona)`: **única** función que calcula semanas (lunes 00:00 Madrid, en UTC). |
| `policy.py` | 3 huecos por semana (R2), cotas técnicas del resultado manual y formato de `Idempotency-Key`. |
| `models.py` | `Participation` y `state_of` (estado derivado, sin columna de estado). |
| `service.py` | Casos de uso; toma `lock_user` antes de escribir. |
| `pagination.py` | Cursor de «Mis retos» `(created_at, id)` descendente, ligado al filtro `state`. |
| `schemas.py`, `errors.py`, `router.py` | Contrato HTTP y errores de dominio. |

## Endpoints
- `GET /league/week`: huecos de la semana, cuántos están usados y cuándo se reinician.
- `GET /challenges/{id}/availability`: qué puede hacer el usuario con el reto, con el motivo, y
  sus participaciones abiertas (para «Continuar»).
- `POST /participations` (`Idempotency-Key` obligatoria): misma clave y mismo contenido devuelve
  la misma participación (201); misma clave con otro contenido, 409 `idempotency_key_reused`.
- `GET /participations?state=active|finished` y `GET /participations/{id}`: solo las propias.

## Reglas que aplica (tests en `tests/rules/`)
- **R1** modalidad fija; **R1b** Liga solo en retos elegibles.
- **R2** 3 huecos por semana (CHECK `slot BETWEEN 1 AND 3`, únicas por hueco).
- **R3 + #2**: el hueco se gasta al confirmar y no se devuelve; sin intentos, se pierde al acabar la semana.
- **R4 + #1**: semana de lunes 00:00 a lunes 00:00 en Madrid, también con cambio de hora.
- **R5 + #10**: Libres ilimitados y sin huecos, pero solo uno abierto por reto (índice único parcial).
- **ADR 0003 §7**: la participación copia `max_attempts`, `metric_kind` y `better` del reto.

## Estado (sin columna)
`state_of` deriva el estado de `completed_at` y `closes_at`. Los filtros SQL usan la misma
definición (`_is_active`), así que lectura y filtros nunca se contradicen:
`completed` (intentos agotados) · `expired` (Liga cuya semana terminó) · `active`.

## Concurrencia y retos retirados
- **Orden de bloqueo:** `lock_user` (el mismo que crear perfil y borrar la cuenta) y después el reto
  con `FOR SHARE`. La sincronización del catálogo bloquea los retos con `FOR UPDATE` y no toma
  cerrojos de usuario, así que no hay ciclos.
- **Borrar la cuenta** borra las participaciones en cascada (FK a `profiles`).
- **Retos archivados o en borrador:** no admiten participaciones nuevas (404 al crear;
  `challenge_unavailable` en disponibilidad), pero las abiertas se pueden terminar.

## Aislamiento
Todas las consultas filtran por el `user_id` del token. La participación de otro usuario responde
404, igual que una inexistente, y ninguna respuesta incluye datos de otros.

## Dependencias
`app.core.locks`, `app.core.auth`, `challenges` (modelo, para la FK y la copia de parámetros) y
`profiles` (`get_profile`).
