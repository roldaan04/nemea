"""Cerrojo único por usuario para todo lo que cambia su cuenta o sus datos competitivos.

ORDEN DE BLOQUEO (evita interbloqueos): cualquier operación que modifique el perfil, la cuenta,
las participaciones o los intentos de un usuario toma **primero** este cerrojo y después solo
toca filas de ese mismo usuario. Al haber un único cerrojo y tomarse siempre el primero, no
puede darse un orden cruzado entre dos transacciones.

Lo usan: crear perfil, borrar cuenta, crear participación, crear intento y registrar o abandonar
un intento.

Espacios de nombres de cerrojos consultivos: 1001 usuario (aquí), 1002 grupo de Liga y 1003
temporada (`ranking.service`), 1004 pareja de usuarios (aquí, amistades de la Fase 7). El de
pareja nunca se toma junto a otro: cada operación de amistad solo toca la fila de esa pareja.
"""

import uuid

from sqlalchemy import text
from sqlalchemy.orm import Session

# Espacio de nombres de los locks consultivos de usuario.
_USER_LOCK_NAMESPACE = 1001
_PAIR_LOCK_NAMESPACE = 1004


def lock_user(session: Session, user_id: uuid.UUID) -> None:
    """Toma el lock consultivo de transacción del usuario (se libera al confirmar o deshacer).

    Dos usuarios cuyo `hashtext` coincida solo se esperan entre sí; nunca se bloquean datos de
    otro usuario.
    """
    session.execute(
        text("SELECT pg_advisory_xact_lock(:namespace, hashtext(:user_id))"),
        {"namespace": _USER_LOCK_NAMESPACE, "user_id": str(user_id)},
    )


def lock_pair(session: Session, a: uuid.UUID, b: uuid.UUID) -> None:
    """Cerrojo de la pareja (a, b), el mismo en ambos sentidos: dos solicitudes cruzadas
    simultáneas se serializan y la segunda ve la primera (y la acepta)."""
    low, high = sorted((str(a), str(b)))
    session.execute(
        text("SELECT pg_advisory_xact_lock(:namespace, hashtext(:key))"),
        {"namespace": _PAIR_LOCK_NAMESPACE, "key": f"{low}:{high}"},
    )
