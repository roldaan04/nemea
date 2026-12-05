"""Configuración de la API por entorno (pydantic-settings).

Los valores salen de variables de entorno o de `apps/api/.env` (nunca versionado). Ver
`.env.example`. Si falta una variable obligatoria, la API no arranca y dice cuál (`load_settings`).
"""

from functools import lru_cache
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

Environment = Literal["local", "test", "staging", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]

_LOCAL_HOSTS = ("http://localhost", "http://127.0.0.1")


class DatabaseSettings(BaseSettings):
    """Solo la conexión a la BD (lo único que necesitan Alembic y los scripts de BD)."""

    # `env_ignore_empty`: `VAR=` (vacía, como en .env.example) cuenta como no definida y se usa el
    # valor por defecto, en lugar de intentar interpretar "" (p. ej. `LOG_JSON=` como booleano).
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", env_ignore_empty=True
    )

    database_url: str = Field(description="URL SQLAlchemy: postgresql+psycopg://user:pass@host/db")

    @field_validator("database_url")
    @classmethod
    def _require_psycopg_driver(cls, value: str) -> str:
        if not value.startswith("postgresql+psycopg://"):
            raise ValueError("DATABASE_URL debe usar el driver psycopg: postgresql+psycopg://…")
        return value


class Settings(DatabaseSettings):
    """Configuración validada al arrancar: si falta algo obligatorio, la API no arranca."""

    environment: Environment = "local"
    app_version: str = "0.1.0"
    log_level: LogLevel = "INFO"
    # `None` = automático: JSON fuera de `local`, consola legible en `local`.
    log_json: bool | None = None
    cors_origins: Annotated[list[str], NoDecode] = []
    # Zona de negocio para semanas de Liga, temporadas y cálculo de edad (decisiones-pendientes #1).
    business_timezone: str = "Europe/Madrid"

    # Supabase Auth: la API valida los JWT con el JWKS público y usa la clave secreta solo para
    # la API de administración (borrado de cuenta). Nunca se registra ni se devuelve.
    supabase_url: str = Field(description="https://<project-ref>.supabase.co")
    supabase_secret_key: SecretStr = Field(description="sb_secret_… (solo backend)")
    supabase_jwt_audience: str = "authenticated"
    # Supabase cachea el JWKS 10 min en su edge y pide no cachearlo más (rotación de claves).
    jwks_cache_ttl_seconds: int = Field(default=600, ge=60, le=600)
    # Vídeos de los intentos (Fase 4): bucket PRIVADO y tamaño máximo por vídeo. El máximo depende
    # del plan de Supabase (el gratuito limita cada archivo a 50 MB).
    attempt_videos_bucket: str = Field(
        default="attempt-videos", pattern=r"^[a-z0-9][a-z0-9_-]{2,62}$"
    )
    # Fase 7: avisos push con Expo. El token de acceso es opcional (solo si se activa «Enhanced
    # Security for Push Notifications» en Expo). Desactivado, los avisos siguen en el feed.
    push_notifications_enabled: bool = True
    expo_push_access_token: SecretStr | None = None
    attempt_video_max_bytes: int = Field(default=50 * 1024 * 1024, ge=1024 * 1024)
    # Panel de revisión (ADR 0012): exige sesión con segundo factor (`aal2`) en `/admin/*`.
    # Solo se desactiva en desarrollo local si hace falta; nunca en producción.
    admin_require_mfa: bool = True

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            value = [origin.strip() for origin in value.split(",") if origin.strip()]
        if isinstance(value, list):
            for origin in value:
                # Orígenes explícitos: un comodín abriría la API a cualquier web (ADR 0012).
                if not isinstance(origin, str) or "*" in origin:
                    raise ValueError("CORS_ORIGINS no admite comodines: lista orígenes exactos")
                if not origin.startswith(("https://", "http://localhost", "http://127.0.0.1")):
                    raise ValueError(f"Origen CORS no válido (https:// o localhost): {origin}")
        return value

    @field_validator("business_timezone")
    @classmethod
    def _validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Zona horaria desconocida: {value}") from exc
        return value

    @field_validator("supabase_url")
    @classmethod
    def _validate_supabase_url(cls, value: str) -> str:
        value = value.rstrip("/")
        if not (value.startswith("https://") or value.startswith(_LOCAL_HOSTS)):
            raise ValueError("SUPABASE_URL debe empezar por https:// (o http://localhost en local)")
        return value

    @field_validator("supabase_secret_key")
    @classmethod
    def _validate_secret_key(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().startswith("sb_secret_"):
            raise ValueError("SUPABASE_SECRET_KEY debe ser una clave secreta nueva (sb_secret_…)")
        return value

    @model_validator(mode="after")
    def _mfa_required_outside_local(self) -> "Settings":
        if not self.admin_require_mfa and self.environment in ("staging", "production"):
            raise ValueError("ADMIN_REQUIRE_MFA no se puede desactivar en staging ni producción")
        return self

    @property
    def use_json_logs(self) -> bool:
        return self.log_json if self.log_json is not None else self.environment != "local"

    @property
    def supabase_issuer(self) -> str:
        """Valor esperado del claim `iss` de los access tokens de Supabase Auth."""
        return f"{self.supabase_url}/auth/v1"

    @property
    def supabase_jwks_url(self) -> str:
        return f"{self.supabase_issuer}/.well-known/jwks.json"

    @property
    def supabase_storage_public_url(self) -> str:
        """Prefijo de los objetos de buckets **públicos** de Supabase Storage (sin barra final)."""
        return f"{self.supabase_url}/storage/v1/object/public"


class ConfigurationError(RuntimeError):
    """Configuración inválida o incompleta. El mensaje nombra las variables de entorno."""


def format_settings_errors(error: ValidationError) -> str:
    """Traduce un ValidationError de Settings a un mensaje legible con nombres de variable."""
    lines = []
    for item in error.errors():
        variable = str(item["loc"][0]).upper() if item["loc"] else "?"
        reason = "falta (obligatoria)" if item["type"] == "missing" else item["msg"]
        lines.append(f"  - {variable}: {reason}")
    return "Configuración inválida (ver apps/api/.env.example):\n" + "\n".join(lines)


def load_settings() -> Settings:
    """Lee la configuración del entorno o lanza `ConfigurationError` con un mensaje claro."""
    try:
        return Settings()  # los obligatorios llegan por entorno
    except ValidationError as exc:
        raise ConfigurationError(format_settings_errors(exc)) from None


@lru_cache
def get_settings() -> Settings:
    """Settings del proceso (cacheadas). Los tests construyen las suyas y no usan esta función."""
    return load_settings()
