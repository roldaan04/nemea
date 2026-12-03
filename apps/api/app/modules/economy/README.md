# Módulo `economy` · Monedas, diamantes, XP, logros y récords

**Responsabilidad:** la economía y la progresión del jugador (Fase 6, ADR 0007; economía v2,
ADR 0009). Todo cambio de saldo es un asiento del libro inmutable (`ledger_entries`, el mismo de
los puntos de ranking) y se proyecta en `wallets` en la misma transacción.

| Archivo | Papel |
|---|---|
| `policy.py` | `ECONOMY_V2` (vigente): bienvenida, monedas semanales, actividad, retraso del cierre semanal, tope semanal de diamantes de Libre, XP. Funciones puras `league_position_xp`, `season_end_xp` y `performance_diamonds`. |
| `levels.py` | `level_for`, `progress_for`, `xp_for_level`: nivel `n` exige `100·n·(n−1)/2` XP. Se deriva; no se guarda. |
| `ledger.py` | `Ledger` (`add` + `flush`): inserta con clave idempotente y suma al monedero solo lo insertado, en orden de `user_id`. Deja **una** celebración `level_up` (`from_level`, `level`, `xp_gained`) que se fusiona mientras no se haya visto. |
| `rewards.py` | `open_wallet`, `sync_weekly_coins`, `charge_entry`, `reward_validation`, `apply_league_rewards`, `reward_season_end`. Lo llaman otros módulos dentro de sus transacciones. |
| `settlement.py` | Cierre semanal: `settle_week`, `due_weeks`, `settle_due_weeks`, `settles_at`. Reparte diamantes y XP por puesto. |
| `achievements.py` | Catálogo `ACHIEVEMENTS` (datos; solo XP), `evaluate` y `unlock`. |
| `models.py` | `Wallet`, `ParticipationReward`, `WeekSettlement`, `PersonalRecord`, `UserAchievement`, `Celebration`. |
| `service.py` / `router.py` | Lecturas `/me/wallet`, `/me/wallet/movements`, `/me/achievements`, `/me/records`, `/me/celebrations` y `POST /me/celebrations/{id}/seen`. |

## Quién llama a qué
- `profiles.create_profile` → `open_wallet` (500 monedas de bienvenida, R10).
- `get_wallet`, `get_availability` y `create_participation` → `sync_weekly_coins`: 450 monedas por
  semana de Liga desde la creación del perfil, con recuperación de semanas sin entrar (R11).
- `participations.create_participation` → `charge_entry`: Liga y Libre se pagan de las monedas
  (R11, R13). Sin saldo → `insufficient_coins`. Se comprueba antes de insertar la participación.
- `review.validate_attempt` → `reward_validation` (XP base, 50 monedas de actividad, récord; si la
  semana ya está cerrada, diamantes de Libre) → `ranking.recompute_group` → `apply_league_rewards`
  (solo actúa si la semana ya está cerrada) → `achievements.evaluate`.
- `app.scripts.settle_weeks` (cron, Fase 9) → `settle_due_weeks` → `settle_week`.
- `ranking.close_season` → `reward_season_end` (XP final y «Ganador de temporada»).

No hay endpoint que conceda monedas, diamantes, XP ni puntos (R12, R14): solo nacen de crear el
perfil, del paso de las semanas, de validar, del cierre semanal o del cierre de temporada.

## Cierre semanal (R15)
- La semana del lunes `L` se cierra el lunes siguiente a las 00:00 (Madrid) **+ 24 h**: margen
  para validar los intentos del domingo. Cada `participation_rewards` guarda su `settles_at`.
- Antes del cierre **no** se pagan diamantes ni XP por puesto: la clasificación aún puede cambiar
  y un diamante gastado no se puede recuperar.
- **Liga:** diamantes y XP según `ParticipationScore` (puntos, puesto, tamaño del grupo).
- **Libre:** percentil frente a todos los resultados validados del reto, con un tope semanal por
  persona (`free_weekly_diamond_cap`, provisional): limita convertir monedas compradas en
  diamantes canjeables.
- Tras el cierre, una validación tardía solo **suma** (nunca baja a nadie). `week_settlements`
  registra cada semana cerrada; cerrar dos veces no paga dos veces (cerrojo 1005 + fila).

## Reglas
- **Claves idempotentes:** `welcome:{user}`, `weekly_coins:{user}:{semana}`, `entry:{participación}`,
  `participation_xp:{p}`, `weekly_activity:{user}:{semana}`, `league_diamonds:{p}:{n}`,
  `league_position_xp:{p}:{n}`, `free_diamonds:{p}:{n}`, `achievement:{logro}:{user}:xp`,
  `season_xp:{temporada}:{user}`.
- **Logros:** solo XP; se ganan una vez (PK `user_id + achievement_key`) y no se pierden.
- **Histórico v1:** los asientos `coins_league_bonus` (bonus de Liga reservado, ya retirado) siguen
  en el libro y en los movimientos; no suman al saldo.

## Concurrencia
Cerrojos de usuario/grupo/temporada/semana (ADR 0006, 0009) **antes** que filas. Los monederos se
actualizan al final de la transacción y en orden de `user_id`, así que dos transacciones que tocan
varios monederos (recálculo de grupo, cierres) nunca se esperan en ciclo. Tests:
`tests/economy/test_ledger.py`, `test_season_end.py` y `test_settlement.py`.

## Pendiente
- Compras de monedas (Fase 8: verificación de recibos en servidor → asiento).
- Canje de diamantes por recompensas reales: revisión legal previa (decisión #18).
