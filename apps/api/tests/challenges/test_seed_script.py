"""Script `app.scripts.seed_challenges`: sincroniza el catálogo real con commits de verdad."""

from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, func, select, text
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.modules.challenges.models import Challenge
from app.modules.challenges.seed_data import CHALLENGES
from app.scripts import seed_challenges


@pytest.fixture
def seeded_database(
    engine: Engine, test_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Engine]:
    """Apunta el script a la BD de tests y deja la tabla vacía al terminar (hace commits)."""
    monkeypatch.setenv("DATABASE_URL", test_settings.database_url)
    yield engine
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE challenges CASCADE"))


def test_seed_command_is_idempotent_and_reports_what_it_did(
    seeded_database: Engine, capsys: pytest.CaptureFixture[str]
) -> None:
    seed_challenges.main()
    first = capsys.readouterr().out
    seed_challenges.main()
    second = capsys.readouterr().out

    total = len(CHALLENGES)
    assert f"{total} nuevos, 0 actualizados, 0 sin cambios" in first
    assert f"0 nuevos, 0 actualizados, {total} sin cambios" in second
    with Session(seeded_database) as session:
        assert session.scalar(select(func.count()).select_from(Challenge)) == total
