"""Valores de política de la Liga y de las participaciones (versionados en git).

Regla R2 (nemea-producto): cada usuario tiene exactamente 3 huecos de Liga por semana, iguales
para Free y Premium. La BD lo garantiza también (CHECK `slot BETWEEN 1 AND 3`).
"""

from typing import Final

LEAGUE_SLOTS_PER_WEEK: Final = 3

# Cotas técnicas provisionales del resultado registrado a mano (Fase 3). NO son reglas de
# producto: solo evitan valores absurdos mientras no hay validación por vídeo (Fase 4).
MAX_COUNT_RESULT: Final = 100_000
MIN_TIME_RESULT_MS: Final = 1
MAX_TIME_RESULT_MS: Final = 3_600_000

# Clave de idempotencia de las operaciones que crean algo (cabecera `Idempotency-Key`).
IDEMPOTENCY_KEY_PATTERN: Final = r"^[A-Za-z0-9_-]{8,100}$"
