# ADR 0004 · Liga semanal, participaciones e intentos

- **Estado:** aceptado
- **Fecha:** 2026-12-02
- **Fase:** 3 (Liga, participaciones e intentos, sin vídeo)

## Contexto

La Fase 3 permite elegir un reto como Liga o Libre, gastar los huecos semanales, hacer los
intentos y registrar el resultado a mano (provisional hasta la Fase 4). Decisiones de producto
tomadas para esta fase (decisiones-pendientes, 2026-12-02):

- **#1:** semana de lunes 00:00 a lunes 00:00, hora de Madrid.
- **#2:** el hueco se gasta al confirmar y no se recupera.
- **#3:** cuenta el mejor intento.
- **#10:** Libres sin límite, pero uno abierto por reto.
- **Intentos:** un intento empezado y no registrado cuenta como gastado. **Revisado el 2026-12-05:** cuenta desde que empieza la grabación (`POST /attempts/{id}/recording`, que la app llama antes de arrancar la cámara); salir antes lo libera. Ver `decisiones-pendientes.md`.

## Decisiones

### 1. La semana se calcula; no hay tabla de semanas
- `league_week(now, zona)` es la **única** función que calcula semanas. Devuelve el lunes local y
  los límites en UTC.
- La medianoche siempre existe en Europe/Madrid, así que los cortes son inequívocos aunque la
  semana de un cambio de hora dure 167 o 169 horas.
- La participación de Liga guarda `league_week_start` y `closes_at` (fin de semana en UTC). Las
  temporadas, que sí necesitan tabla, llegan en la Fase 5.

### 2. Huecos y modalidad: garantías en la BD
- `slot BETWEEN 1 AND 3` y unique `(user_id, league_week_start, slot)`: no hay cuarto hueco ni un
  hueco ocupado dos veces (R2).
- Unique `(user_id, challenge_id, league_week_start)`: un reto se usa como Liga una vez por semana.
- Índice único parcial `(user_id, challenge_id) WHERE mode = 'free' AND completed_at IS NULL`: una
  sola Libre abierta por reto (#10).
- CHECK de coherencia: los campos de Liga son obligatorios en Liga y nulos en Libre.
- La participación **copia** `max_attempts`, `metric_kind` y `better` del reto (ADR 0003 §7). La
  sincronización del catálogo se niega a cambiar esos campos, `league_eligible` y
  `time_limit_seconds` en retos con participaciones.

### 3. Estado derivado, sin columna de estado (cuándo una participación es `completed`)
No existe columna `status` en `participations`. El estado se deriva siempre de dos hechos
inmutables una vez fijados, con **la misma definición** en Python (`state_of`) y en SQL
(`_is_active`):

| Estado | Condición |
|---|---|
| `completed` | `completed_at` no es nulo |
| `expired` | Liga, sin `completed_at`, y `now ≥ closes_at` |
| `active` | el resto |

- **`completed_at` se fija en la misma transacción** que cierra el último intento posible, es
  decir, cuando hay `max_attempts` intentos y ninguno está en curso. Da igual que ese último
  intento se registre o se abandone.
- **`expired` no se escribe:** es consecuencia del paso del tiempo y no necesita ninguna tarea
  programada (YAGNI: sin workers).
- Como los filtros (`state=active|finished`) usan la misma expresión, la lectura de una
  participación y su aparición en «Mis retos» nunca se contradicen.

### 4. Intentos en curso al acabar la semana
- Al acabar la semana de Liga, un intento `in_progress` se considera `abandoned`
  (`attempt_status_of`): la lectura lo muestra así desde el primer segundo y **no admite
  resultado** (409 `participation_closed`).
- La **primera escritura** posterior sobre esa participación (registrar, abandonar o empezar) lo
  persiste: `status = 'abandoned'` y `abandoned_at = closes_at` (cuándo dejó de admitir
  resultados, no cuándo se escribió).

### 5. Intentos: ciclo de vida y horas del servidor
- Estados: `in_progress` → `submitted` (con resultado) o `abandoned` (sin él).
  - Un CHECK obliga a que los campos coincidan con el estado.
  - Un índice único parcial permite como mucho un intento en curso por participación.
  - Unique `(participation_id, number)`.
- `started_at`, `submitted_at` y `abandoned_at` los pone el servidor. El cliente solo envía el
  valor; los campos extra se rechazan con 422.
- `best_result` es una proyección que se actualiza en la misma transacción que cada resultado
  (R9: máximo si `better = higher`, mínimo si `lower`).
- Cotas técnicas provisionales del resultado manual: de 0 a 100.000 repeticiones, y de 1 ms a 1 h.
  No son regla de producto.
- R8 (anuncio antes del intento N+1 para Free) queda como punto de enganche comentado en
  `start_attempt`. Llega en la Fase 8.

### 6. Idempotencia
- `POST /participations` y `POST /participations/{id}/attempts` exigen `Idempotency-Key`
  (8–100 caracteres `[A-Za-z0-9_-]`). La clave es única por usuario (participaciones) o por
  participación (intentos), y además se comprueba entre todas las participaciones del usuario.
- **Misma clave y mismo contenido:** se devuelve el mismo recurso con el mismo código (201). El
  cuerpo refleja su **estado actual**: no se guarda una copia de la respuesta original; los
  intentos posteriores aparecen.
- **Misma clave con otro contenido:** 409 `idempotency_key_reused`.
- Registrar el mismo valor dos veces es idempotente; otro valor sobre un intento ya cerrado
  responde 409 `attempt_not_in_progress`. Abandonar es idempotente.
- El móvil genera la clave **una vez por intención** (al abrir la confirmación o al pulsar
  «Empezar intento») y la reutiliza en reintentos y dobles toques.

### 7. Orden de bloqueo (sin interbloqueos)
1. **Primero el cerrojo de usuario:** toda escritura de un usuario (crear perfil, borrar cuenta,
   crear participación, empezar, registrar o abandonar un intento) toma antes que nada el lock
   consultivo `lock_user` (`app.core.locks`).
2. **Después, el reto:** crear una participación lee el reto con `FOR SHARE`. La sincronización del
   catálogo bloquea los retos jugados con `FOR UPDATE` y nunca toma cerrojos de usuario.

El orden es siempre usuario → reto. Hay tests con hilos y commits reales para:
- 4 elecciones de Liga simultáneas (solo entran 3);
- un doble toque con la misma clave;
- dos inicios de intento a la vez;
- registrar y abandonar el mismo intento a la vez;
- borrar la cuenta a mitad de una creación o de un intento.

### 8. Retos retirados y aislamiento
- **Retos archivados o en borrador:** no admiten participaciones nuevas (404 al crear;
  `challenge_unavailable` en `/availability`), pero las abiertas se pueden terminar y aparecen en
  `open_participations` para «Continuar».
- **Aislamiento:** todas las consultas filtran por el `user_id` del token. Lo ajeno responde 404,
  igual que lo inexistente, y ninguna respuesta contiene datos de otros. Hay un test que recorre
  todas las lecturas.
- **Borrar la cuenta** borra participaciones e intentos en cascada (FK a `profiles` y a
  `participations`).

## Consecuencias
- **Positivas:**
  - las reglas R1–R9 están respaldadas por restricciones de la BD y por tests de reglas;
  - no hay tareas programadas;
  - no hay estados duplicados que puedan contradecirse;
  - las operaciones de Liga son seguras ante reintentos y concurrencia.
- **Riesgos y deuda:**
  - **Resultados autodeclarados:** no se debe abrir la Liga a usuarios reales antes de la
    validación por vídeo (Fase 4).
  - **Intentos colgados:** si alguien cierra la app con un intento en curso, ese intento bloquea
    el siguiente hasta que lo abandone desde la app. Es intencionado (antitrampas).
  - **Respuesta idempotente:** devuelve el estado actual, no una copia de la original.
  - **Límite de peticiones:** sigue en memoria, para una sola instancia (ADR 0002 §7).
