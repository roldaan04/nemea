"""Factoría de retos para tests: por defecto, un reto publicado y completo."""

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.modules.challenges.models import REQUIRED_WHEN_PUBLISHED, Challenge


def build_challenge(**overrides: Any) -> Challenge:
    suffix = uuid.uuid4().hex[:8]
    fields: dict[str, Any] = {
        "id": uuid.uuid4(),
        "slug": f"reto-{suffix}",
        "status": "published",
        "title": f"Reto {suffix}",
        "short_description": "Descripción corta.",
        "discipline": "strength",
        "difficulty": "medium",
        "league_eligible": True,
        "max_attempts": 2,
        "entry_cost_coins": 100,
        "diamonds_min": 10,
        "diamonds_max": 50,
        "metric_kind": "count",
        "better": "higher",
        "unit_label": "repeticiones",
        "time_limit_seconds": None,
        "format": "Formato.",
        "scoring": "Qué cuenta.",
        "attempt_end": "Cuándo termina.",
        "rules": ["Regla 1"],
        "validation": "Cómo grabar.",
        "technique": "Técnica.",
        "warm_up": ["Calentamiento"],
        "safety": ["Seguridad"],
        "image_path": f"challenges/reto-{suffix}.jpg",
        "featured_rank": None,
        "sort_order": 0,
    }
    fields.update(overrides)
    return Challenge(**fields)


def add_challenge(session: Session, **overrides: Any) -> Challenge:
    challenge = build_challenge(**overrides)
    session.add(challenge)
    session.flush()
    return challenge


def draft_fields() -> dict[str, Any]:
    """Campos de contenido vacíos: un borrador con solo slug y título."""
    return {"status": "draft", **dict.fromkeys(REQUIRED_WHEN_PUBLISHED)}
