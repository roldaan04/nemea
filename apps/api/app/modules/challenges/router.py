"""Endpoints del catálogo de retos (solo lectura, requieren sesión).

ORDEN DE RUTAS: `/challenges/highlights` se declara ANTES de `/challenges/{challenge_id}`.
Starlette resuelve en orden de declaración; al revés, «highlights» se intentaría leer como UUID y
respondería 422. Un test lo protege.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.database import get_db
from app.core.errors import error_responses
from app.modules.challenges import service
from app.modules.challenges.schemas import ChallengeDetail, ChallengeHighlights, ChallengePage

router = APIRouter(prefix="/challenges", tags=["challenges"])
DbSession = Annotated[Session, Depends(get_db)]


def get_media_url(request: Request) -> str:
    """URL base pública de las imágenes del catálogo (derivada de `SUPABASE_URL`)."""
    return service.media_base_url(request.app.state.settings.supabase_storage_public_url)


MediaUrl = Annotated[str, Depends(get_media_url)]


@router.get(
    "",
    summary="Catálogo de retos",
    description=(
        "Retos publicados, ordenados por el catálogo y paginados con cursor. "
        "`league_eligible=true` filtra los retos de Liga; `false`, los «Solo libre». "
        "El cursor va ligado al filtro con el que se obtuvo."
    ),
    response_model=ChallengePage,
    responses=error_responses(401, 422),
)
def list_challenges(
    _user: CurrentUser,
    session: DbSession,
    media_url: MediaUrl,
    league_eligible: Annotated[bool | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
    cursor: Annotated[str | None, Query(max_length=200)] = None,
) -> ChallengePage:
    return service.list_challenges(
        session, league_eligible=league_eligible, limit=limit, cursor=cursor, media_url=media_url
    )


@router.get(
    "/highlights",
    summary="Retos destacados y recomendados",
    description="Retos para Inicio. Los recomendados nunca repiten un destacado.",
    response_model=ChallengeHighlights,
    responses=error_responses(401),
)
def get_challenge_highlights(
    _user: CurrentUser, session: DbSession, media_url: MediaUrl
) -> ChallengeHighlights:
    return service.get_highlights(session, media_url=media_url)


@router.get(
    "/{challenge_id}",
    summary="Detalle de un reto",
    description="Ficha completa: reglas, validación, técnica, calentamiento y seguridad.",
    response_model=ChallengeDetail,
    responses=error_responses(401, 404, 422),
)
def get_challenge(
    challenge_id: uuid.UUID, _user: CurrentUser, session: DbSession, media_url: MediaUrl
) -> ChallengeDetail:
    return service.get_challenge(session, challenge_id, media_url=media_url)
