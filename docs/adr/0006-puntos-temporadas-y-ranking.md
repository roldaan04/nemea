# ADR 0006 · Puntos de Liga, temporadas mensuales y rankings

- **Estado:** aceptado
- **Fecha:** 2026-12-03
- **Fase:** 5 (puntuación, ranking y temporadas)

## Contexto

Desde la Fase 4 solo cuentan los intentos validados por un revisor (R9). La Fase 5 convierte esos
resultados en puntos de ranking (R18, R21), los agrupa en temporadas mensuales (R20) y ofrece
rankings mensual e histórico (R19). El usuario decidió el 2026-12-03 las dudas #1 (corte de
temporada), #4 (ventana de comparación), #5 (desempates), #6 (pocos participantes) y #12 (puntos
tras cerrar una temporada).

## Decisiones

### 1. Grupo de comparación y recálculo (#4)
- Un grupo es el conjunto de participaciones **de Liga** del **mismo reto** y la **misma semana de
  Liga**, con al menos un intento validado (`best_result` no nulo). Libres, pendientes y
  rechazados no puntúan ni cuentan en el grupo (R18).
- Cada validación de un intento de Liga recalcula el grupo entero, en la misma transacción que la
  validación (`review.validate_attempt` → `ranking.service.recompute_group`). Rechazar no cambia
  `best_result`, así que no recalcula nada.
- Los puntos de una participación pueden bajar si entran mejores resultados, hasta que se congela
  su temporada.

### 2. Tabla de puntos (#5, #6, R21)
- Función pura `score_for(rank, n)` con tabla versionada `r21-v1`:
  - **Podio fijo:** 1.º 120, 2.º 110 y 3.º 105, aunque haya pocos participantes; quien está solo
    se lleva 120.
  - **Resto:** se calcula el percentil `p = rank / n` y se interpola linealmente entre las anclas
    (0 → 100, 5 % → 95, 10 % → 90, 20 % → 80, 50 % → 50, 70 % → 30, 100 % → 10). Se redondea
    hacia arriba en los medios y el mínimo es 1: todo validado suma algo.
- **Empates:** ranking de competición («1, 2, 2, 4»). Los empatados comparten el mejor puesto y los
  mismos puntos; no gana quien lo hizo antes.
- Cada puntuación guarda `table_version`. Cambiar la tabla es crear una versión nueva, nunca
  editar la anterior. Las cifras siguen siendo provisionales de producto: se ajustan con datos
  reales.

### 3. Temporadas (#1, #12, R20)
- Una temporada es el **mes natural en hora de Madrid** (`seasons.id` «AAAA-MM»; las fechas se
  guardan en UTC). Una participación pertenece a la temporada del instante en que se crea.
  `created_at` lo fija ahora el reloj del servidor de la API (antes era `now()` de la BD; en
  producción coinciden), igual que `started_at`.
- El **día 1** del mes siguiente es margen para validar: lo pendiente de la temporada anterior aún
  suma y `GET /seasons/current` sigue devolviendo la anterior, con estado `validating`.
- El **día 2 a las 00:00** la temporada se congela. Sus puntos ya no cambian aunque el grupo crezca
  (una semana puede cruzar dos meses). Una participación validada después no gana puntos, pero sí
  cuenta en el grupo para los demás.
- `app.scripts.close_seasons` (idempotente) guarda la clasificación final en `season_standings` y
  marca `closed_at`. Mientras no se ejecuta, el ranking de una temporada congelada se calcula al
  vuelo con los mismos datos (ya no cambian), así que el resultado es el mismo.

### 4. Libro inmutable y proyección (CLAUDE.md, regla 4)
- `ledger_entries`: un asiento por **cambio** de puntos (`delta` ≠ 0, positivo o negativo), con
  clave idempotente única `league_score:{participation_id}:{n}`. La suma de asientos de una
  participación es igual a sus puntos actuales.
- Un trigger de PostgreSQL impide `UPDATE` y `DELETE`. Solo permite anonimizar `user_id` (FK
  `ON DELETE SET NULL` al borrar la cuenta, RGPD). El asiento guarda `participation_id` sin FK para
  sobrevivir al borrado.
- `participation_scores` es la proyección de los puntos actuales (puntos, puesto, tamaño del
  grupo). La lectura de rankings la suma; se escribe en la misma transacción que el asiento.

### 5. Concurrencia
- Orden único de cerrojos: el del **usuario autor** (`lock_user`, espacio 1001), después el del
  **grupo** (`pg_advisory_xact_lock(1002, hashtext('reto:semana'))`). Nunca se pide un cerrojo de
  usuario teniendo el de grupo, así que no hay ciclos. Dos validaciones simultáneas del mismo grupo
  se serializan y la segunda ve el resultado confirmado de la primera (test con commits reales).
- El cierre de temporada usa su propio cerrojo (espacio 1003) y es idempotente.

### 6. API y privacidad
- `GET /seasons/current`, `GET /rankings/season?season=AAAA-MM&limit=` y `GET /rankings/all-time`.
  Devuelven el top (hasta 100) y la fila propia en `me`, aunque no esté en el top.
- Un ranking solo expone perfil público (usuario, nombre visible y avatar), puntos y número de
  participaciones que puntúan, con `is_me` en lugar de ids. Nunca resultados de intentos de otros
  (se mantiene el ajuste 8 de la Fase 3).
- `ParticipationResponse` añade `league_points`, `league_rank` y `league_field_size` (opcionales:
  las apps instaladas los ignoran).

## Aplazado
- **Ranking de amigos:** Fase 7 (todavía no hay amistades). La pestaña muestra «llega pronto».
- **XP de cierre de temporada:** Fase 6, con el libro de XP y la tabla de niveles (#9).
- **Borrar una cuenta no recalcula su grupo:** los demás conservan sus puntos. Se acepta: recalcular
  movería puntos ya vistos por motivos ajenos al juego.
- **Rendimiento:** los rankings se calculan sumando la proyección en cada petición. Es suficiente
  para el volumen actual. Si crece, se añade una vista materializada o una caché, con una medición
  previa (YAGNI).
- **Ejecución programada del cierre:** el script se lanza a mano o desde el cron del despliegue
  (Fase 9).

## Consecuencias
- Pagar no puede dar puntos: solo `recompute_group` escribe en el libro, y solo lo llama la
  validación de un revisor.
- Rehacer la puntuación (p. ej. con `r21-v2`) es añadir asientos de ajuste, nunca editar los
  existentes.
