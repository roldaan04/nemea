"""Configuración de la API por entorno (pydantic-settings).

Los valores salen de variables de entorno o de `apps/api/.env` (nunca versionado). Ver
`.env.example`. Las credenciales de Supabase se añadirán en la Fase 1, cuando se usen.
"""

from functools import lru_cache
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

Environment = Literal["local", "test", "staging", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]


class Settings(BaseSettings):
    """Configuración validada al arrancar: si falta algo obligatorio, la API no arranca."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: Environment = "local"
    app_version: str = "0.1.0"
    database_url: str = Field(description="URL SQLAlchemy: postgresql+psycopg://user:pass@host/db")
    log_level: LogLevel = "INFO"
    # `None` = automático: JSON fuera de `local`, consola legible en `local`.
    log_json: bool | None = None
    cors_origins: Annotated[list[str], NoDecode] = []
    # Zona de negocio para semanas de Liga y temporadas (decisiones-pendientes #1, propuesta).
    business_timezone: str = "Europe/Madrid"

    @field_validator("database_url")
    @classmethod
    def _require_psycopg_driver(cls, value: str) -> str:
        if not value.startswith("postgresql+psycopg://"):
            raise ValueError("DATABASE_URL debe usar el driver psycopg: postgresql+psycopg://…")
        return value

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("business_timezone")
    @classmethod
    def _validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Zona horaria desconocida: {value}") from exc
        return value

    @property
    def use_json_logs(self) -> bool:
        return self.log_json if self.log_json is not None else self.environment != "local"


@lru_cache
def get_settings() -> Settings:
    """Settings del proceso (cacheadas). Los tests construyen las suyas y no usan esta función."""
    return Settings()  # database_url llega por entorno
