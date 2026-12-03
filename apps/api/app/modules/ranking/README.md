# Módulo `ranking` · Puntos de Liga, temporadas y rankings

**Responsabilidad:** convertir los resultados validados de Liga en puntos de ranking (R18, R21),
agruparlos por temporada mensual (R20) y servir los rankings mensual e histórico (R19). Diseño:
ADR 0006.

| Archivo | Papel |
|---|---|
| `scoring.py` | `score_for(rank, n)` (función pura, tabla versionada `r21-v1`) y `competition_ranks` (empates «1, 2, 2, 4»). |
| `seasons.py` | `season_of`, `season_by_id` y `current_season`: mes natural en Madrid, día 1 de margen, congelada el día 2 a las 00:00. |
| `models.py` | `Season`, `ParticipationScore` (proyección), `LedgerEntry` (libro inmutable) y `SeasonStanding` (clasificación final). |
| `service.py` | `recompute_group`, `close_season`, `closable_seasons`, `season_ranking`, `all_time_ranking` y `circle_ranking` (amigos o grupo, Fase 7). |
| `router.py` | `GET /seasons/current`, `GET /rankings/season?season=AAAA-MM` y `GET /rankings/all-time`. Expone `season_response` y `ranking_entry` para los rankings de círculo de `social`. |

Cierre de temporadas (idempotente; lánzalo a diario o el día 2 de cada mes):

```bash
uv run python -m app.scripts.close_seasons
```

## Reglas
- **Quién puntúa:** solo participaciones de Liga con algún intento validado (`best_result`). Libres,
  pendientes y rechazados no puntúan ni cuentan en el grupo.
- **Grupo (#4):** mismo reto y misma semana de Liga. Cada validación de Liga recalcula el grupo
  entero en la misma transacción (`review.validate_attempt` → `recompute_group`).
- **Puntos (#5, #6):** podio fijo 120/110/105; resto por percentil `rank/n` interpolado entre
  anclas; siempre > 0. Los empatados comparten puesto y puntos.
- **Temporada (#1, #12):** la del instante en que se creó la participación (`created_at`, reloj del
  servidor). Si está congelada, sus puntos no cambian aunque el grupo crezca, y si no tenía, ya no
  los gana. Sí sigue contando en el grupo para los demás.
- **Libro (CLAUDE.md, regla 4):** cada cambio de puntos es un asiento con `delta` y clave
  idempotente `league_score:{participation_id}:{n}`. La suma de asientos = puntos actuales. Un
  trigger impide `UPDATE`/`DELETE`, salvo anonimizar `user_id` al borrar la cuenta. Desde la
  Fase 6 el mismo libro guarda monedas, bonus de Liga, diamantes y XP (módulo `economy`); los
  puntos son el activo `ranking_points`.
- **Economía en el recálculo (Fase 6):** `recompute_group` recibe el `Ledger` de la transacción y
  ajusta diamantes y XP por puesto de cada miembro no congelado (`economy.rewards`). Devuelve los
  jugadores en el podio para evaluar logros. `close_season` añade la XP de fin de temporada y el
  logro «Ganador de temporada».
- **Privacidad:** los rankings solo exponen perfil público (usuario, nombre, avatar) y puntos;
  nunca resultados ni ids de otros usuarios. La fila propia llega en `me` aunque no esté en el top.
- **Círculos (Fase 7, R19):** `circle_ranking` recalcula los puestos dentro de una lista cerrada
  de usuarios (amigos, grupo) con los mismos puntos; incluye a quien tiene 0 y, en temporadas
  cerradas, usa la clasificación congelada.

## Concurrencia
Orden de cerrojos: usuario autor (`lock_user`, espacio 1001) → grupo (espacio 1002, clave
`reto:semana`). Nunca se toma un cerrojo de usuario con el de grupo tomado. El cierre de temporada
usa su propio cerrojo (espacio 1003). Los monederos se actualizan al final, en orden de
`user_id` (`Ledger.flush`). Test: `tests/ranking/test_ledger_and_recompute.py`.

## Pendiente
- Borrar una cuenta no recalcula a los demás del grupo: sus puntos quedan como estaban.
