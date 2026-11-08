"""Identificador de petición (`X-Request-ID`) y log de acceso estructurado.

Middleware ASGI puro (sin BaseHTTPMiddleware) para no interferir con respuestas en streaming.
"""

import re
import time
import uuid
from contextvars import ContextVar

import structlog
from starlette.datastructures import MutableHeaders
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

REQUEST_ID_HEADER = "X-Request-ID"
# Se acepta el id del cliente solo si es corto y seguro para logs; si no, se genera uno nuevo.
_VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
logger = structlog.get_logger("app.access")


def current_request_id(request: Request | None = None) -> str | None:
    """Id de la petición en curso (para incluirlo en respuestas de error)."""
    if request is not None:
        request_id = getattr(request.state, "request_id", None)
        if isinstance(request_id, str):
            return request_id
    return request_id_var.get()


def _route_template(scope: Scope) -> str | None:
    """Plantilla de la ruta que atendió la petición (Starlette la deja en `scope["route"]`)."""
    path = getattr(scope.get("route"), "path", None)
    return path if isinstance(path, str) else None


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        incoming = dict(scope["headers"]).get(REQUEST_ID_HEADER.lower().encode(), b"").decode()
        request_id = incoming if _VALID_REQUEST_ID.match(incoming) else uuid.uuid4().hex
        token = request_id_var.set(request_id)
        # También en `request.state`: el handler de errores 500 se ejecuta fuera de este
        # middleware, cuando la contextvar ya se ha restaurado.
        scope.setdefault("state", {})["request_id"] = request_id
        structlog.contextvars.bind_contextvars(request_id=request_id)
        started = time.perf_counter()
        status_code = 500

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                MutableHeaders(scope=message)[REQUEST_ID_HEADER] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            logger.info(
                "request_completed",
                method=scope["method"],
                # Plantilla de la ruta (`/usernames/{username}/availability`), nunca el path real:
                # puede llevar datos personales (auditoría I6). Sin ruta resuelta (404), `None`.
                route=_route_template(scope),
                status_code=status_code,
                duration_ms=round((time.perf_counter() - started) * 1000, 1),
            )
            structlog.contextvars.unbind_contextvars("request_id", "user_id")
            request_id_var.reset(token)
