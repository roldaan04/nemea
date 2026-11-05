"""Sincronización del catálogo versionado (`seed_data.py`) con la BD de la API.

- Upsert por `slug` en una sola sentencia (`INSERT … ON CONFLICT DO UPDATE`): idempotente y
  segura ante ejecuciones simultáneas.
- Solo actualiza las filas cuyo contenido cambió (`IS DISTINCT FROM`): repetir la
  sincronización no toca `updated_at` ni genera escrituras.
- No borra retos que falten en el seed: retirar un reto se hace con `status = "archived"`.
- No hace commit: la transacción la controla quien llama.

Aviso para la Fase 3: cuando existan participaciones, cambiar campos competitivos
(`max_attempts`, métrica, `league_eligible`) de un reto en juego será injusto. Antes de esa fase
este módulo debe negarse a hacerlo (ver ADR 0003).
"""

from collections.abc import Iterable
from dataclasses import asdict, dataclass
from typing import Any

from sqlalchemy import func, literal_column, or_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from sqlalchemy.sql.dml import ReturningInsert

from app.modules.challenges.models import Challenge
from app.modules.challenges.seed_data import ChallengeSeed


@dataclass(frozen=True, slots=True)
class SyncReport:
    inserted: int
    updated: int
    unchanged: int


def sync_catalog(session: Session, seeds: Iterable[ChallengeSeed]) -> SyncReport:
    """Inserta o actualiza cada reto del seed por `slug`.

    Raises:
        ValueError: si el seed repite un slug.
        sqlalchemy.exc.IntegrityError: si un reto incumple las restricciones de la BD (p. ej.
            publicado sin campos de seguridad o con un rango de diamantes imposible).
    """
    rows = [_to_row(seed) for seed in seeds]
    slugs = [row["slug"] for row in rows]
    if len(slugs) != len(set(slugs)):
        raise ValueError("El seed del catálogo repite algún slug")
    if not rows:
        return SyncReport(inserted=0, updated=0, unchanged=0)

    statement = insert(Challenge).values(rows)
    content_columns = [name for name in rows[0] if name != "slug"]
    upsert: ReturningInsert[str, bool] = statement.on_conflict_do_update(
        index_elements=[Challenge.slug],
        set_={
            **{name: statement.excluded[name] for name in content_columns},
            "updated_at": func.now(),
        },
        where=or_(
            *(
                getattr(Challenge, name).is_distinct_from(statement.excluded[name])
                for name in content_columns
            )
        ),
    ).returning(Challenge.slug, literal_column("xmax = 0").label("inserted"))

    # Postgres solo devuelve las filas insertadas o actualizadas; las intactas no aparecen.
    # `xmax = 0` distingue una inserción de una actualización.
    written = session.execute(upsert).all()
    inserted = sum(1 for row in written if row.inserted)
    updated = len(written) - inserted
    return SyncReport(inserted=inserted, updated=updated, unchanged=len(rows) - len(written))


def _to_row(seed: ChallengeSeed) -> dict[str, Any]:
    row = asdict(seed)
    # Las tuplas del seed se guardan como arrays de Postgres (listas).
    for name in ("rules", "warm_up", "safety"):
        if row[name] is not None:
            row[name] = list(row[name])
    return row
