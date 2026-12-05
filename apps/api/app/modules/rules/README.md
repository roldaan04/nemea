# Módulo `rules` · Reglas del juego en cifras

**Responsabilidad:** `GET /rules` devuelve las cifras que la app explica en la guía «Cómo
funciona»: huecos de Liga (R2), tabla de puntos (R21), temporadas (R20), monedas (R10, R11),
diamantes (R15–R17), XP y niveles (R22, R23). Los logros (R25) ya salen de `/me/achievements`.

- Sin tablas ni estado: `service.game_rules()` lee la **misma configuración versionada** que
  aplican las reglas (`economy.policy`, `ranking.scoring`, `ranking.seasons`,
  `participations.policy`, `economy.levels`). Son módulos de configuración pública, no internals:
  si cambia una cifra, la guía cambia sola y nunca contradice al backend.
- Requiere sesión. `Cache-Control: private, max-age=3600` (el móvil también lo cachea una hora).
- Nada de lo que devuelve depende de Premium (R26): pagar no cambia ninguna cifra competitiva.
- Tests: `tests/game_rules/test_rules_api.py` comprueba que cada cifra coincide con la función
  que la aplica (`score_for`, `performance_diamonds`, `level_for`…).
