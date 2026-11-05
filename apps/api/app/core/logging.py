"""Logging estructurado con structlog.

- JSON en entornos desplegados, consola legible en local.
- Los logs de librerías (uvicorn, sqlalchemy) pasan por el mismo pipeline.
- Nunca se registran secretos: `redact_sensitive` enmascara claves sensibles.
"""

import logging
import re
from collections.abc import MutableMapping
from typing import Any

import structlog
from structlog.tracebacks import ExceptionDictTransformer

from app.core.config import Settings

REDACTED = "[REDACTED]"
# Secretos y datos personales: nunca deben llegar a los logs (el user_id UUID sí, es pseudónimo).
_SENSITIVE_KEY = re.compile(
    r"authorization|passw(or)?d|secret|token|cookie|jwt|(api|service|role|private|access)[_-]?key"
    r"|e-?mail|birth|username|display[_-]?name",
    re.I,
)


def redact_sensitive(
    _logger: Any, _method: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    """Procesador structlog: sustituye por `[REDACTED]` cualquier valor de clave sensible."""
    for key in list(event_dict):
        if _SENSITIVE_KEY.search(key):
            event_dict[key] = REDACTED
    return event_dict


def configure_logging(settings: Settings) -> None:
    """Configura structlog y el logging estándar. Idempotente (se puede llamar varias veces)."""
    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        redact_sensitive,
    ]
    renderer: structlog.types.Processor
    if settings.use_json_logs:
        # Sin variables locales: los frames contienen peticiones, cabeceras y tokens.
        shared_processors.append(
            structlog.processors.ExceptionRenderer(
                ExceptionDictTransformer(show_locals=False, use_rich=False)
            )
        )
        renderer = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer()

    structlog.configure(
        processors=[*shared_processors, structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    handler = logging.StreamHandler()
    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            foreign_pre_chain=shared_processors,
            processors=[structlog.stdlib.ProcessorFormatter.remove_processors_meta, renderer],
        )
    )
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(settings.log_level)
    # Uvicorn registra su propio access log; usamos el nuestro (con request_id) en su lugar.
    logging.getLogger("uvicorn.access").handlers = []
    logging.getLogger("uvicorn.access").propagate = False
