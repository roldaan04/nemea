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

# Vídeo de cada intento (Fase 4). Cotas técnicas provisionales; el tamaño máximo es configuración
# (`ATTEMPT_VIDEO_MAX_BYTES`, depende del plan de Supabase).
VIDEO_EXTENSIONS: Final = {"video/mp4": "mp4", "video/quicktime": "mov"}
MIN_VIDEO_DURATION_MS: Final = 1_000
# 10 minutos (el reto más largo del catálogo) más 30 s de margen para empezar y terminar.
MAX_VIDEO_DURATION_MS: Final = 630_000
# Las URL de subida firmadas de Supabase Storage valen 2 horas (no es configurable).
SIGNED_UPLOAD_TTL_SECONDS: Final = 7_200
# Enlaces de descarga para revisores: lo justo para ver el vídeo.
REVIEW_VIDEO_URL_TTL_SECONDS: Final = 600


def video_path(user_id: object, attempt_id: object, content_type: str) -> str:
    """Ruta del vídeo: plana por usuario, para poder borrarlo todo al borrar la cuenta."""
    return f"{user_id}/{attempt_id}.{VIDEO_EXTENSIONS[content_type]}"
