"""Limitación de peticiones (rate limiting) básica, en memoria.

DEUDA TÉCNICA (ADR 0002): el estado vive en el proceso, así que solo es correcto con UNA
instancia de la API. Con varias réplicas cada una contaría por separado; entonces habrá que
mover el contador a un almacén compartido (Redis o la propia BD).

Ventana fija por (nombre de límite, usuario). Suficiente para frenar abusos en endpoints
sensibles; no pretende ser un control de tráfico exacto.
"""

import math
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from fastapi import Request, status

from app.core.auth import CurrentUser
from app.core.errors import AppError

# Cada cuántas comprobaciones se purgan las ventanas caducadas (acota la memoria).
_PRUNE_EVERY = 1000


class RateLimitedError(AppError):
    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(
            code="rate_limited",
            message="Demasiados intentos. Espera un momento y vuelve a probar.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details={"retry_after_seconds": retry_after_seconds},
            headers={"Retry-After": str(retry_after_seconds)},
        )


@dataclass(slots=True)
class _Window:
    started_at: float
    count: int


class RateLimiter:
    """Contador de ventana fija, seguro entre hilos. El reloj es inyectable para los tests."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._windows: dict[tuple[str, str], tuple[_Window, float]] = {}
        self._checks = 0

    def hit(self, name: str, key: str, limit: int, window_seconds: float) -> int | None:
        """Registra un intento. Devuelve los segundos de espera si se supera el límite."""
        with self._lock:
            now = self._clock()
            self._checks += 1
            if self._checks % _PRUNE_EVERY == 0:
                self._prune(now)
            entry = self._windows.get((name, key))
            if entry is None or now - entry[0].started_at >= window_seconds:
                self._windows[(name, key)] = (_Window(started_at=now, count=1), window_seconds)
                return None
            window = entry[0]
            if window.count >= limit:
                return max(1, math.ceil(window.started_at + window_seconds - now))
            window.count += 1
            return None

    def _prune(self, now: float) -> None:
        expired = [k for k, (w, length) in self._windows.items() if now - w.started_at >= length]
        for key in expired:
            del self._windows[key]


class RateLimit:
    """Dependencia FastAPI: limita las peticiones de cada usuario autenticado a un endpoint."""

    def __init__(self, name: str, limit: int, window_seconds: float) -> None:
        self.name = name
        self.limit = limit
        self.window_seconds = window_seconds

    def __call__(self, request: Request, user: CurrentUser) -> None:
        limiter: RateLimiter = request.app.state.rate_limiter
        retry_after = limiter.hit(self.name, str(user.id), self.limit, self.window_seconds)
        if retry_after is not None:
            raise RateLimitedError(retry_after)
