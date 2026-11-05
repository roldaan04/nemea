"""Casos de uso del catálogo. No conoce HTTP: recibe sesión, filtros y la URL base de imágenes.

Solo se exponen retos `published`. Los borradores no existen para el cliente (404) y los
archivados llegarán con la Fase 3, cuando haya historial que los referencie.
"""

import uuid
from typing import Final

from sqlalchemy import Select, select, tuple_
from sqlalchemy.orm import Session

from app.modules.challenges.errors import ChallengeNotFoundError, IncompleteChallengeError
from app.modules.challenges.models import Challenge
from app.modules.challenges.pagination import CatalogCursor, decode_cursor, encode_cursor
from app.modules.challenges.schemas import (
    Better,
    ChallengeDetail,
    ChallengeHighlights,
    ChallengeMetric,
    ChallengePage,
    ChallengeSummary,
    DiamondReward,
)

# Bucket público de Supabase Storage con las imágenes del catálogo (sin datos personales).
CHALLENGE_MEDIA_BUCKET: Final = "challenge-media"
# Límites de presentación de Inicio (no son reglas de negocio).
FEATURED_LIMIT: Final = 5
RECOMMENDED_LIMIT: Final = 6


def media_base_url(storage_public_url: str) -> str:
    """URL base de las imágenes del catálogo a partir del prefijo público de Storage."""
    return f"{storage_public_url}/{CHALLENGE_MEDIA_BUCKET}"


def list_challenges(
    session: Session,
    *,
    league_eligible: bool | None,
    limit: int,
    cursor: str | None,
    media_url: str,
) -> ChallengePage:
    """Página del catálogo publicado, ordenada por `(sort_order, id)`.

    Args:
        league_eligible: `True` = pestaña Liga; `False` = «Solo libre»; `None` = todos.
        cursor: cursor de la página anterior; debe haberse creado con el mismo filtro.

    Raises:
        InvalidCursorError: cursor mal formado o creado con otro filtro.
    """
    query = _published().order_by(Challenge.sort_order, Challenge.id)
    if league_eligible is not None:
        query = query.where(Challenge.league_eligible.is_(league_eligible))
    if cursor is not None:
        after = decode_cursor(cursor, league_eligible=league_eligible)
        query = query.where(
            tuple_(Challenge.sort_order, Challenge.id) > (after.sort_order, after.challenge_id)
        )

    # Se pide uno de más para saber si hay página siguiente sin un COUNT.
    rows = list(session.scalars(query.limit(limit + 1)))
    page, has_more = rows[:limit], len(rows) > limit
    next_cursor = None
    if has_more:
        last = page[-1]
        next_cursor = encode_cursor(CatalogCursor(last.sort_order, last.id, league_eligible))
    return ChallengePage(
        items=[to_summary(challenge, media_url) for challenge in page], next_cursor=next_cursor
    )


def get_highlights(session: Session, *, media_url: str) -> ChallengeHighlights:
    """Destacados editoriales (`featured_rank`) y recomendados (resto, por orden de catálogo).

    Los recomendados excluyen a los destacados: Inicio nunca repite un reto. La lógica vive en el
    servidor para poder personalizarla sin publicar otra versión de la app.
    """
    featured = session.scalars(
        _published()
        .where(Challenge.featured_rank.is_not(None))
        .order_by(Challenge.featured_rank)
        .limit(FEATURED_LIMIT)
    )
    recommended = session.scalars(
        _published()
        .where(Challenge.featured_rank.is_(None))
        .order_by(Challenge.sort_order, Challenge.id)
        .limit(RECOMMENDED_LIMIT)
    )
    return ChallengeHighlights(
        featured=[to_summary(challenge, media_url) for challenge in featured],
        recommended=[to_summary(challenge, media_url) for challenge in recommended],
    )


def get_challenge(session: Session, challenge_id: uuid.UUID, *, media_url: str) -> ChallengeDetail:
    """Ficha completa de un reto publicado.

    Raises:
        ChallengeNotFoundError: si no existe o no está publicado.
    """
    challenge = session.scalar(_published().where(Challenge.id == challenge_id))
    if challenge is None:
        raise ChallengeNotFoundError
    return ChallengeDetail(
        **to_summary(challenge, media_url).model_dump(),
        format=_required(challenge.format, "format"),
        scoring=_required(challenge.scoring, "scoring"),
        attempt_end=_required(challenge.attempt_end, "attempt_end"),
        rules=_required(challenge.rules, "rules"),
        validation=_required(challenge.validation, "validation"),
        technique=_required(challenge.technique, "technique"),
        warm_up=_required(challenge.warm_up, "warm_up"),
        safety=_required(challenge.safety, "safety"),
    )


def to_summary(challenge: Challenge, media_url: str) -> ChallengeSummary:
    return ChallengeSummary(
        id=challenge.id,
        slug=challenge.slug,
        title=challenge.title,
        short_description=_required(challenge.short_description, "short_description"),
        discipline=_required(challenge.discipline, "discipline"),
        difficulty=_required(challenge.difficulty, "difficulty"),
        league_eligible=challenge.league_eligible,
        max_attempts=_required(challenge.max_attempts, "max_attempts"),
        entry_cost_coins=_required(challenge.entry_cost_coins, "entry_cost_coins"),
        reward_diamonds=DiamondReward(
            min=_required(challenge.diamonds_min, "diamonds_min"),
            max=_required(challenge.diamonds_max, "diamonds_max"),
        ),
        metric=ChallengeMetric(
            kind=_required(challenge.metric_kind, "metric_kind"),
            better=_better(challenge),
            unit_label=_required(challenge.unit_label, "unit_label"),
            time_limit_seconds=challenge.time_limit_seconds,
        ),
        image_url=f"{media_url}/{_required(challenge.image_path, 'image_path')}",
    )


def _published() -> Select[Challenge]:
    return select(Challenge).where(Challenge.status == "published")


def _better(challenge: Challenge) -> Better:
    value = _required(challenge.better, "better")
    if value == "higher":
        return "higher"
    if value == "lower":
        return "lower"
    raise IncompleteChallengeError(f"Reto {challenge.slug}: valor de better inesperado")


def _required[T](value: T | None, field: str) -> T:
    if value is None:
        raise IncompleteChallengeError(f"Reto publicado sin el campo obligatorio {field}")
    return value
