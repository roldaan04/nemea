"""Exporta el contrato OpenAPI de la API a `apps/api/openapi.json`.

El móvil genera su cliente tipado a partir de este archivo (`npm run api:types`). Un test
comprueba que el archivo versionado coincide con el código: si cambias un endpoint, ejecuta

    uv run python -m app.scripts.export_openapi

No necesita BD ni red: la app se construye con configuración de marcador de posición.
"""

import json
from pathlib import Path
from typing import Any

from pydantic import SecretStr

from app.core.config import Settings
from app.main import create_app

OPENAPI_PATH = Path(__file__).resolve().parents[2] / "openapi.json"


def build_openapi() -> dict[str, Any]:
    settings = Settings(
        environment="test",
        database_url="postgresql+psycopg://placeholder:placeholder@localhost:5432/placeholder",
        supabase_url="https://placeholder.supabase.co",
        supabase_secret_key=SecretStr("sb_secret_placeholder"),
        _env_file=None,
    )
    return create_app(settings).openapi()


def render_openapi() -> str:
    return json.dumps(build_openapi(), indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def main() -> None:
    OPENAPI_PATH.write_text(render_openapi(), encoding="utf-8", newline="\n")
    print(f"OpenAPI exportado a {OPENAPI_PATH}")  # noqa: T201 - salida de un script de CLI


if __name__ == "__main__":
    main()
