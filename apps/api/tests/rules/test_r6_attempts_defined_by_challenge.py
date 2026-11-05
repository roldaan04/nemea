"""Regla R6 (nemea-producto): cada reto define `max_attempts`, igual para todos los usuarios.

En la Fase 2 se protege que el catálogo no tenga nada que dependa de quién pregunta. La parte
de «los intentos no cambian por pagar» (R7, R8, R26) se añade con participaciones en la Fase 3.
"""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.auth_support import AuthHeaders
from tests.challenges.factories import add_challenge


def test_every_user_sees_the_same_attempts_for_a_challenge(
    client: TestClient, db_session: Session, auth_headers: AuthHeaders
) -> None:
    challenge = add_challenge(db_session, max_attempts=2)
    first_user, second_user = auth_headers(uuid.uuid4()), auth_headers(uuid.uuid4())

    for path in ("/challenges", "/challenges/highlights", f"/challenges/{challenge.id}"):
        first = client.get(path, headers=first_user)
        second = client.get(path, headers=second_user)
        assert first.status_code == second.status_code == 200
        assert first.json() == second.json(), path

    detail = client.get(f"/challenges/{challenge.id}", headers=first_user).json()
    assert detail["max_attempts"] == 2
