# Feature `ranking` · Temporadas y rankings

**Responsabilidad:** la pestaña Ranking (pantallas.md §6).

- `api.ts`: `useSeasonRanking` (`GET /rankings/season`, temporada actual), `useAllTimeRanking`
  (`GET /rankings/all-time`) y `useFriendsRanking` (`GET /rankings/friends`, Fase 7). Solo se pide
  la pestaña visible. `rankingKeys.friendsAll()` lo invalida `features/social` al cambiar amigos.
- `screens/RankingScreen` (contenedor) y `RankingView` (vista pura): pestañas Mensual · Histórico
  · Amigos; podio, filas y tu fila resaltada. `?tab=friends` (aviso «te han superado») abre Amigos;
  con solo tú en el círculo, el vacío invita a añadir amigos. Si no estás en el top recibido, tu fila queda fija
  abajo. Estados de carga, error (con «Reintentar»), vacío y tira para actualizar.
- `components/`: `Podium` (corona `ranking`, anillo `primary` al 1.º; con empates muestra el
  puesto real), `RankRow` y `SeasonHeader` (días restantes o «día de margen»).
- `format.ts`: nombre de la temporada, estado, puntos y lecturas accesibles completas.

**Reglas:** R18–R21. Los puntos, los puestos y el estado de la temporada los calcula el backend; el
móvil solo los pinta. Amigos usa los mismos puntos de Liga que el ranking global (R19).

Los puntos de cada participación de Liga (puntos, puesto y tamaño del grupo) se ven en
`features/participations` (pantalla de participación).
