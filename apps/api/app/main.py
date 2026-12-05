"""Punto de entrada de la API.

Se usa como factoría para que la configuración se lea al arrancar (no al importar) y los tests
puedan crear la app con sus propios settings y dependencias externas falsas:

    uv run uvicorn app.main:create_app --factory --reload
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRoute

from app.core.auth import JwksCache, TokenVerifier, http_jwks_fetcher
from app.core.config import Settings, get_settings
from app.core.database import create_db_engine, create_session_factory
from app.core.errors import ErrorResponse, register_exception_handlers
from app.core.logging import configure_logging
from app.core.rate_limit import RateLimiter
from app.core.request_context import REQUEST_ID_HEADER, RequestContextMiddleware
from app.core.supabase_admin import HttpSupabaseAdmin, SupabaseAdmin
from app.core.supabase_storage import HttpSupabaseStorage, SupabaseStorage
from app.modules.challenges.router import router as challenges_router
from app.modules.economy.router import router as economy_router
from app.modules.health.router import router as health_router
from app.modules.notifications.push import ExpoPushClient, PushClient
from app.modules.notifications.router import router as notifications_router
from app.modules.participations.router import router as participations_router
from app.modules.profiles.router import router as profiles_router
from app.modules.ranking.router import router as ranking_router
from app.modules.review.router import router as review_router
from app.modules.rules.router import router as rules_router
from app.modules.social.router import router as social_router


def _operation_id(route: APIRoute) -> str:
    """operationId estable y legible en el OpenAPI (= nombre de la función del endpoint)."""
    return route.name


def create_app(
    settings: Settings | None = None,
    *,
    token_verifier: TokenVerifier | None = None,
    supabase_admin: SupabaseAdmin | None = None,
    supabase_storage: SupabaseStorage | None = None,
    push_client: PushClient | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings)
    engine = create_db_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        engine.dispose()

    # Ni la documentación interactiva ni el esquema se publican en producción (auditoría M1): el
    # contrato versionado es `openapi.json` del repo.
    public_docs = settings.environment != "production"
    app = FastAPI(
        title="NEMEA API",
        version=settings.app_version,
        lifespan=lifespan,
        responses={500: {"model": ErrorResponse, "description": "Error inesperado"}},
        generate_unique_id_function=_operation_id,
        docs_url="/docs" if public_docs else None,
        openapi_url="/openapi.json" if public_docs else None,
        redoc_url=None,
    )
    app.state.settings = settings
    app.state.session_factory = create_session_factory(engine)
    # El JWKS se descarga de forma perezosa (primera petición autenticada), no al arrancar.
    app.state.token_verifier = token_verifier or TokenVerifier(
        JwksCache(
            http_jwks_fetcher(settings.supabase_jwks_url),
            ttl_seconds=settings.jwks_cache_ttl_seconds,
        ),
        issuer=settings.supabase_issuer,
        audience=settings.supabase_jwt_audience,
    )
    app.state.supabase_admin = supabase_admin or HttpSupabaseAdmin(
        settings.supabase_url, settings.supabase_secret_key
    )
    app.state.supabase_storage = supabase_storage or HttpSupabaseStorage(
        settings.supabase_url, settings.supabase_secret_key, settings.attempt_videos_bucket
    )
    app.state.rate_limiter = RateLimiter()
    # Sin cliente (push desactivado), los avisos se quedan en el feed y no se envían.
    if push_client is None and settings.push_notifications_enabled:
        push_client = ExpoPushClient(settings.expo_push_access_token)
    app.state.push_client = push_client

    register_exception_handlers(app)
    if settings.cors_origins:
        # CORS solo afecta a clientes web (admin futuro / Expo web); las apps nativas no lo usan.
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type", REQUEST_ID_HEADER],
            expose_headers=[REQUEST_ID_HEADER, "Retry-After"],
        )
    app.add_middleware(RequestContextMiddleware)

    app.include_router(health_router)
    app.include_router(profiles_router)
    app.include_router(challenges_router)
    app.include_router(participations_router)
    app.include_router(review_router)
    app.include_router(ranking_router)
    app.include_router(economy_router)
    app.include_router(social_router)
    app.include_router(notifications_router)
    app.include_router(rules_router)
    return app
