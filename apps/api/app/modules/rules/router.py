"""`GET /rules`: reglas del juego en cifras para la guía «Cómo funciona» de la app."""

from fastapi import APIRouter, Request, Response

from app.core.auth import CurrentUser
from app.core.errors import error_responses
from app.modules.rules.schemas import GameRules
from app.modules.rules.service import game_rules

router = APIRouter(prefix="/rules", tags=["rules"])
CACHE_SECONDS = 3600


@router.get(
    "",
    summary="Reglas del juego",
    description=(
        "Huecos de Liga, puntos por puesto, temporadas, monedas, diamantes, XP y niveles, leídos "
        "de la misma configuración versionada que aplica la API. Los logros están en "
        "`/me/achievements`."
    ),
    response_model=GameRules,
    responses=error_responses(401),
)
def get_rules(_user: CurrentUser, request: Request, response: Response) -> GameRules:
    response.headers["Cache-Control"] = f"private, max-age={CACHE_SECONDS}"
    return game_rules(timezone=request.app.state.settings.business_timezone)
