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
