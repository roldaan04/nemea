# Feature `ranking` · Temporadas y rankings

**Responsabilidad:** la pestaña Ranking (pantallas.md §6).

- `api.ts`: `useSeasonRanking` (`GET /rankings/season`, temporada actual), `useAllTimeRanking`
  (`GET /rankings/all-time`) `useFriendsRanking` (`GET /rankings/friends`, Fase 7) y `useChallengeRanking`
  (`GET /rankings/challenges/{id}?week=`, ADR 0011) y `useWeekLeaders`
  (`GET /rankings/challenges/leaders`). Solo se pide
  la pestaña visible. `rankingKeys.friendsAll()` lo invalida `features/social` al cambiar amigos.
- `screens/RankingScreen` (contenedor) y `RankingView` (vista pura): pestañas Mensual · Histórico
  · Amigos · Por reto; cualquier fila, el podio o tu fila fija abren el perfil del jugador
  (`/players/[username]`); podio, filas y tu fila resaltada. `?tab=friends` (aviso «te han superado») abre Amigos;
  con solo tú en el círculo, el vacío invita a añadir amigos. Si no estás en el top recibido, tu fila queda fija
  abajo. Estados de carga, error (con «Reintentar»), vacío y tira para actualizar.
- `components/`: `Podium` (corona `ranking`, anillo `primary` al 1.º; con empates muestra el
  puesto real), `RankRow` (`RankRowLayout` admite una cifra y un detalle, p. ej. marca y `+110 pts`),
  `SeasonHeader` (días restantes o «día de margen»), `ChallengeRankingPanel` (selector de retos de
  Liga, semana ←/→, marca validada y puntos de cada uno) y `MySeasonCard` («Tu temporada»: puesto, distancia al de delante y huecos de Liga),
  `WeekLeaders` (carrusel de líderes por reto; abre «Por reto» con ese reto) y `ScoreBreakdown` (de dónde salen los
  puntos del mes: reto, semana, marca, puesto y puntos; lo usan los perfiles).
- `format.ts`: nombre de la temporada, estado, puntos, `ordinal`/`standingLabel` («2.º de 5»),
  `pointsGainLabel` («+110 pts»), `weekLabel` y lecturas accesibles completas.

**Reglas:** R18–R21. Los puntos, los puestos y el estado de la temporada los calcula el backend; el
móvil solo los pinta. Amigos usa los mismos puntos de Liga que el ranking global (R19).

Los puntos de cada participación de Liga (puntos, puesto y tamaño del grupo) se ven en
`features/participations` (pantalla de participación y tarjetas de «Mis retos»).
