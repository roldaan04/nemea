# Módulo `economy` · Monedas, bonus de Liga, diamantes, XP, logros y récords

**Responsabilidad:** la economía y la progresión del jugador (Fase 6, ADR 0007). Todo cambio de
saldo es un asiento del libro inmutable (`ledger_entries`, el mismo de los puntos de ranking) y
se proyecta en `wallets` en la misma transacción.

| Archivo | Papel |
|---|---|
| `policy.py` | `ECONOMY_V1`: cifras versionadas (bienvenida, monedas semanales, bonus de Liga, XP) y funciones puras `league_position_xp`, `season_end_xp` y `performance_diamonds`. |
| `levels.py` | `level_for`, `progress_for`, `xp_for_level`: nivel `n` exige `100·n·(n−1)/2` XP. Se deriva; no se guarda. |
| `ledger.py` | `Ledger` (`add` + `flush`): inserta con clave idempotente y suma al monedero solo lo insertado, en orden de `user_id`. Deja la celebración `level_up`. |
| `rewards.py` | `open_wallet`, `charge_entry`, `reward_validation`, `apply_league_rewards`, `reward_season_end`. Lo llaman otros módulos dentro de sus transacciones. |
| `achievements.py` | Catálogo `ACHIEVEMENTS` (datos), `evaluate` y `unlock`. |
| `models.py` | `Wallet`, `ParticipationReward`, `PersonalRecord`, `UserAchievement`, `Celebration`. |
| `service.py` / `router.py` | Lecturas `/me/wallet`, `/me/wallet/movements`, `/me/achievements`, `/me/records`, `/me/celebrations` y `POST /me/celebrations/{id}/seen`. |

## Quién llama a qué
- `profiles.create_profile` → `open_wallet` (500 monedas de bienvenida, R10).
- `participations.create_participation` → `charge_entry`: Liga del bonus semanal (R11), Libre de
  las monedas generales (R13). Se comprueba antes de insertar la participación.
- `review.validate_attempt` → `reward_validation` (XP base, monedas semanales, diamantes de Libre,
  récord) → `ranking.recompute_group` → `apply_league_rewards` (diamantes y XP por puesto) →
  `achievements.evaluate`.
- `ranking.close_season` → `reward_season_end` (XP final y «Ganador de temporada»).

No hay endpoint que conceda monedas, diamantes, XP ni puntos (R12, R14): solo nacen de validar o
cerrar temporada.

## Reglas
- **Claves idempotentes:** `welcome:{user}`, `league_bonus:{user}:{semana}`, `entry:{participación}`,
  `participation_xp:{p}`, `weekly_activity:{user}:{semana}`, `league_diamonds:{p}:{n}`,
  `league_position_xp:{p}:{n}`, `free_diamonds:{p}:{n}`, `achievement:{logro}:{user}:{activo}`,
  `season_xp:{temporada}:{user}`.
- **Ajustables hasta congelar:** diamantes y XP por puesto en Liga se ajustan con asientos +/−
  (como los puntos) mientras la temporada no está congelada. `participation_rewards` guarda lo
  ganado por participación.
- **Libres:** diamantes por percentil frente a todos los resultados validados del reto, sin tope
  diario (#8). Solo suben.
- **Bonus de Liga:** `wallets.league_bonus_week` + `league_bonus_coins`. Si la semana ya no es la
  actual, el bonus caducó: el primer asiento de la semana nueva reinicia el saldo.
- **Logros:** se ganan una vez (PK `user_id + achievement_key`) y no se pierden.

## Concurrencia
Cerrojos de usuario/grupo/temporada (ADR 0006) **antes** que filas. Los monederos se actualizan al
final de la transacción y en orden de `user_id`, así que dos transacciones que tocan varios
monederos (recálculo de grupo, cierre) nunca se esperan en ciclo. Tests:
`tests/economy/test_ledger.py` y `tests/economy/test_season_end.py`.

## Pendiente
- Compras de monedas (Fase 8: verificación de recibos en servidor → asiento).
- Gastar diamantes (tienda cosmética): aún sin decidir.
