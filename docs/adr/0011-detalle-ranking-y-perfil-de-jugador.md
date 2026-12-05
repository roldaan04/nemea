# ADR 0011 · Detalle del ranking, ranking por reto y perfil de jugador

- **Estado:** aceptado
- **Fecha:** 2026-12-05
- **Fase:** 7 (social), sobre la puntuación de la Fase 5

## Contexto

El ranking mostraba solo totales («340 pts»). Nadie sabía de dónde salían esos puntos, qué marca
había hecho cada uno ni qué había que batir. Desde un grupo no se podía abrir el perfil de los
miembros, y desde los rankings tampoco. «Mis retos» no decía cuánto llevabas ni en qué puesto
ibas en cada reto.

Hasta ahora el ranking nunca enseñaba resultados ajenos. Solo un amigo veía el perfil de otro
amigo (`GET /friends/{id}`).

## Decisión

1. **Visibilidad mixta** (decisión del usuario, 2026-12-05):
   - **Cualquiera** ve de cualquier jugador sus retos de Liga puntuados del mes, su **mejor marca
     validada**, su puesto en ese reto y semana, los puntos que le dio y sus récords validados.
     Son datos competitivos, ya públicos en forma de puntos.
   - **Solo su círculo** (amigos y compañeros de grupo) ve lo que está jugando esta semana
     (`in_play`): intentos usados, pendientes de validar y retos Libres activos. Para el resto,
     `in_play` es `null`.
   - **Nunca** se exponen vídeos, intentos rechazados ni datos privados. El `user_id` interno de
     un desconocido sale como `null`.
   - Un bloqueo en cualquier sentido responde `404 user_not_found`, igual que un usuario
     inexistente.
2. **Perfil ajeno de solo lectura.** Las acciones (quitar, aceptar/rechazar, bloquear) solo
   aparecen con un amigo o con quien te pide amistad. Con desconocidos y compañeros de grupo, no
   hay acciones.
3. **Ranking por reto = semana de Liga.** `GET /rankings/challenges/{challenge_id}?week=` ordena
   la mejor marca validada (`best_result`) de las participaciones de Liga de ese reto y semana.
   Usa `competition_ranks`, igual que la puntuación (R21): el grupo que se ve es exactamente el
   que reparte los puntos. `week` debe ser lunes y no puede ser posterior a la semana en curso
   (`422 invalid_league_week`). Sin `week`, se usa la semana en curso. Devuelve `previous_week` y
   `next_week` (null en la semana en curso). Un reto inexistente o «Solo libre» devuelve
   `404 challenge_not_found`.
4. **Perfil de jugador** por id (`GET /players/{user_id}`: amigos, grupos, avisos) o por usuario
   (`GET /players/by-username/{username}`: los rankings solo exponen el username). Incluye:
   - `season_scores`: una fila por `ParticipationScore` del mes. Suma exactamente
     `season_points` (test R18).
   - `season_rank`: puesto congelado si la temporada está cerrada; si está viva,
     1 + jugadores con más puntos.
   - `in_play` y `records`.
5. **Ranking mensual menos vacío** (añadido el mismo día tras revisarlo en el móvil):
   - `RankingResponse.ahead`: quien va justo por delante de ti (aunque no esté en el top
     recibido). Lo calcula la API (`row_ahead`) también en amigos y grupos. Campo opcional: no
     rompe clientes.
   - `GET /rankings/challenges/leaders?week=`: para cada reto de Liga publicado, quién va primero
     (empatados incluidos), cuántos tienen marca y tu fila. Una consulta para toda la semana;
     incluye los retos sin marcas para invitar a estrenarlos.
6. **`GET /friends/{user_id}` queda `deprecated`** pero se mantiene, porque las apps instaladas
   lo usan. Se retirará cuando ninguna versión soportada lo llame.

### Móvil

- Ranking: cuarta pestaña **«Por reto»** (selector de retos de Liga + semana ←/→). Cada fila
  muestra la marca y los puntos (`+110 pts`). Todas las filas, el podio y tu fila fija abren el
  perfil (`/players/[username]`).
- Ranking mensual: bajo el podio, **«Tu temporada»** (puesto, puntos, «Te faltan 100 pts para
  alcanzar a X (1.º)» y huecos de Liga de la semana con «Jugar reto de Liga» →
  `/challenges?tab=league`) y **«Líderes de la semana»** (carrusel por reto; tocar uno abre
  «Por reto» con ese reto). Luego, «Clasificación».
- Grupo: el ranking del grupo y la lista de miembros abren el perfil.
- Perfil de jugador (`PlayerProfileScreen`, sustituye a `FriendProfileScreen`): nivel, puntos y
  puesto del mes, «Puntos» (de dónde salen: cada fila abre el reto), «En juego esta semana»
  (solo círculo) y récords.
- Mis retos: cada tarjeta muestra la marca validada, «2.º de 5 · +110 pts» y
  «te quedan N intentos · N por validar».
- Perfil propio: sección «Tus puntos del mes» con el desglose y «Ver mis retos»
  (`/challenges?tab=mine`).

## Alternativas descartadas

- **Todo público, incluido `in_play`.** Daría pistas de actividad en tiempo real a desconocidos.
  Es innecesario para competir y más delicado con menores.
- **Todo solo para amigos.** Contradice el objetivo: saber qué marca batir en un ranking global.
- **Ranking por reto acumulado del mes o histórico.** No coincide con cómo se reparten los
  puntos (por semana) y mezclaría grupos distintos.

## Consecuencias

- Las marcas validadas pasan a ser visibles para cualquier usuario autenticado. **Riesgo
  abierto #15 (menores):** la edad mínima es 14 años y la exposición se limita a username,
  nombre visible y cifras. Antes de publicar, la revisión legal debe confirmar que el ranking
  público con marcas es aceptable para menores, o pedir un modo privado.
- `season_position` hace un agregado por temporada en cada perfil. Con el volumen actual es
  barato; si crece, se materializará la clasificación viva.
- Contrato: se añaden endpoints y esquemas sin romper nada. El cliente tipado se regenera
  (`npm run api:types`).
