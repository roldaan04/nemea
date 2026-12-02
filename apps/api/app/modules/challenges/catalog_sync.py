"""Sincronización del catálogo versionado (`seed_data.py`) con la BD de la API.

- Upsert por `slug` en una sola sentencia (`INSERT … ON CONFLICT DO UPDATE`): idempotente y
  segura ante ejecuciones simultáneas.
- Solo actualiza las filas cuyo contenido cambió (`IS DISTINCT FROM`): repetir la
  sincronización no toca `updated_at` ni genera escrituras.
- No borra retos que falten en el seed: retirar un reto se hace con `status = "archived"`.
- No hace commit: la transacción la controla quien llama.

- ADR 0003 §7: se niega a cambiar campos competitivos (`COMPETITIVE_FIELDS`) de un reto que ya
  tiene participaciones. Para cambiarlos hay que crear un reto nuevo (otro slug) y archivar el
  anterior. Bloquea esos retos (`FOR UPDATE`) mientras comprueba y escribe; crear una
  participación los lee con `FOR SHARE`, así que la comprobación no tiene carreras.
"""

from collections.abc import Iterable
from dataclasses import asdict, dataclass
from typing import Any

from sqlalchemy import column, exists, func, literal_column, or_, select, table
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from sqlalchemy.sql.dml import ReturningInsert

from app.modules.challenges.models import Challenge
from app.modules.challenges.seed_data import ChallengeSeed

# Campos que deciden la competición: no cambian en un reto que ya se ha jugado (ADR 0003 §7).
COMPETITIVE_FIELDS = (
    "max_attempts",
    "metric_kind",
    "better",
    "league_eligible",
    "time_limit_seconds",
)

# Referencia ligera a la tabla de participaciones: este módulo no depende del de participaciones
# (que sí depende de este), así no hay ciclo de importaciones.
_participations = table("participations", column("challenge_id"))


class CompetitiveFieldChangeError(ValueError):
    """El seed cambia campos competitivos de retos que ya tienen participaciones."""

    def __init__(self, changes: dict[str, list[str]]) -> None:
        self.changes = changes
        detail = "; ".join(f"{slug}: {', '.join(fields)}" for slug, fields in changes.items())
        super().__init__(
            "No se pueden cambiar campos competitivos de retos ya jugados (crea un reto nuevo y "
            f"archiva el anterior): {detail}"
        )


@dataclass(frozen=True, slots=True)
class SyncReport:
    inserted: int
    updated: int
    unchanged: int


def sync_catalog(session: Session, seeds: Iterable[ChallengeSeed]) -> SyncReport:
    """Inserta o actualiza cada reto del seed por `slug`.

    Raises:
        ValueError: si el seed repite un slug.
        CompetitiveFieldChangeError: si cambia campos competitivos de un reto con participaciones.
        sqlalchemy.exc.IntegrityError: si un reto incumple las restricciones de la BD (p. ej.
            publicado sin campos de seguridad o con un rango de diamantes imposible).
    """
    rows = [_to_row(seed) for seed in seeds]
    slugs = [row["slug"] for row in rows]
    if len(slugs) != len(set(slugs)):
        raise ValueError("El seed del catálogo repite algún slug")
    if not rows:
        return SyncReport(inserted=0, updated=0, unchanged=0)
    _guard_competitive_changes(session, {row["slug"]: row for row in rows})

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


def _guard_competitive_changes(session: Session, rows_by_slug: dict[str, dict[str, Any]]) -> None:
    played = session.scalars(
        select(Challenge)
        .where(
            Challenge.slug.in_(rows_by_slug),
            exists().where(_participations.c.challenge_id == Challenge.id),
        )
        .with_for_update()
    )
    changes = {
        challenge.slug: changed
        for challenge in played
        if (
            changed := [
                name
                for name in COMPETITIVE_FIELDS
                if getattr(challenge, name) != rows_by_slug[challenge.slug][name]
            ]
        )
    }
    if changes:
        raise CompetitiveFieldChangeError(changes)


def _to_row(seed: ChallengeSeed) -> dict[str, Any]:
    row = asdict(seed)
    # Las tuplas del seed se guardan como arrays de Postgres (listas).
    for name in ("rules", "warm_up", "safety"):
        if row[name] is not None:
            row[name] = list(row[name])
    return row
