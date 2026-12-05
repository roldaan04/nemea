# `tests/rules/` · Invariantes de negocio

Un test por regla de la skill `nemea-producto`, nombrado por la regla:
`test_r2_three_league_slots_per_week.py`, `test_r7_attempts_cannot_be_bought.py`…

- Fase 2: `test_r6_attempts_defined_by_challenge.py` (la BD exige intentos ≥ 1 en todo reto publicado, la API publica los de cada reto y el catálogo no depende del usuario).
- Fase 3, Bloque 1: R1, R1b, R2, R3, R4 y R5 (`test_r1_*` … `test_r5_*`). `conftest.py` reutiliza las
  fixtures de participaciones (reloj y jugador).
- Fase 3, Bloque 2: R6 (copia en la participación), R7 y R9 con los intentos.
- Fase 4: R9 con intentos validados por un revisor.
- Fase 5: R18 (solo Liga puntúa), R19 (ranking mensual e histórico), R20 (temporada mensual, día
  de margen y congelación) y R21 (tabla de puntos, empates y recálculo).
- Fase 6: R10 (bienvenida y monedas semanales), R11 (bonus de Liga reservado), R12 (las monedas no
  compran nada competitivo), R13 (coste de los Libres), R14 y R15 (diamantes solo por rendimiento
  validado o logros), R22 (XP), R23 (niveles), R24 (récords) y R25 (logros). **R16** (tope diario
  de diamantes en Libres) se decidió «sin tope» (#8): lo cubre
  `test_r15_*::test_no_daily_cap_on_free_diamonds`. Para la economía se usa `newcomer`/
  `make_newcomer` (monedero real con la bienvenida y su asiento); `player` tiene monedas de sobra
  sin asiento para no interferir en el resto de reglas.
- Fase 7: R19 con amigos y grupos (`test_r19_friends_and_group_rankings.py`: mismos puntos,
  puesto dentro del círculo) y R28 (grupos con ranking interno y avisos de cambio de posición; no
  dan nada competitivo ni económico). El chat de R28 está aplazado (#15). **R29** (pieza
  compartible con enlace al reto) es del móvil: la cubren los tests de `ShareCard`/`shareResult`
  en `apps/mobile/src/features/share/`.
- ADR 0011 (detalle del ranking): R18 con el desglose de puntos del perfil
  (`test_r18_score_breakdown_adds_up.py`: la suma de `season_scores` es exactamente el total) y R21
  con el ranking por reto (`test_r21_challenge_ranking_matches_scoring.py`: mismos puestos y
  puntos que la puntuación del grupo reto + semana). La visibilidad mixta la cubre
  `tests/social/test_player_profile.py`.
