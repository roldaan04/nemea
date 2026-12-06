"""Seed del catálogo: datos válidos y sincronización idempotente por slug."""

import dataclasses
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.challenges.catalog_sync import (
    CompetitiveFieldChangeError,
    SyncReport,
    sync_catalog,
)
from app.modules.challenges.models import Challenge
from app.modules.challenges.seed_data import CHALLENGES, KNOWN_DISCIPLINES, ChallengeSeed
from app.modules.participations.models import Participation
from tests.challenges.factories import add_challenge
from tests.participations.support import add_profile, new_key

PUBLISHED = [seed for seed in CHALLENGES if seed.status == "published"]
# Originales de las fotos que se suben al bucket `challenge-media` (docs/brand/fotos/README.md).
PHOTOS_DIR = Path(__file__).resolve().parents[4] / "docs" / "brand" / "fotos"


class TestSeedData:
    def test_published_challenges_use_known_disciplines(self) -> None:
        assert {seed.discipline for seed in PUBLISHED} <= set(KNOWN_DISCIPLINES)

    def test_each_published_image_matches_its_slug(self) -> None:
        # Los nombres de archivo del bucket deben coincidir con `image_path`.
        for seed in PUBLISHED:
            assert seed.image_path == f"challenges/{seed.slug}.jpg"

    def test_every_published_challenge_has_warm_up_and_safety(self) -> None:
        for seed in PUBLISHED:
            assert seed.warm_up, seed.slug
            assert seed.safety, seed.slug

    def test_each_published_image_has_its_original_photo(self) -> None:
        for seed in PUBLISHED:
            assert seed.image_path is not None
            assert (PHOTOS_DIR / seed.image_path).is_file(), seed.image_path

    def test_catalogue_v2_decisions(self) -> None:
        by_slug = {seed.slug: seed for seed in CHALLENGES}

        # P1 y P3 (2026-12-06): «Precisión» nunca se publicó; queda oculta y la sustituye
        # «Tiros libres seguidos», de Liga y con techo alto (sin empates masivos, #24).
        assert by_slug["precision"].status == "draft"
        free_throws = by_slug["tiros-libres-seguidos"]
        assert free_throws.status == "published"
        assert free_throws.league_eligible is True
        assert (free_throws.metric_kind, free_throws.better) == ("count", "higher")
        # C2: 100 metros sigue en «Solo libre» (decisiones-pendientes #11).
        assert by_slug["100-metros"].league_eligible is False
        # 5 retos de Liga para 3 huecos semanales (R2).
        assert sum(seed.league_eligible for seed in PUBLISHED) == 5

    def test_featured_ranks_and_sort_orders_are_unique(self) -> None:
        ranks = [seed.featured_rank for seed in CHALLENGES if seed.featured_rank is not None]
        orders = [seed.sort_order for seed in CHALLENGES]
        assert len(ranks) == len(set(ranks))
        assert len(orders) == len(set(orders))


class TestSync:
    def test_the_real_seed_satisfies_the_database_constraints(self, db_session: Session) -> None:
        report = sync_catalog(db_session, CHALLENGES)

        assert report == SyncReport(inserted=len(CHALLENGES), updated=0, unchanged=0)
        stored = db_session.scalars(select(Challenge.slug)).all()
        assert set(stored) == {seed.slug for seed in CHALLENGES}

    def test_running_it_twice_changes_nothing(self, db_session: Session) -> None:
        sync_catalog(db_session, CHALLENGES)

        report = sync_catalog(db_session, CHALLENGES)

        assert report == SyncReport(inserted=0, updated=0, unchanged=len(CHALLENGES))

    def test_only_changed_challenges_are_updated(self, db_session: Session) -> None:
        sync_catalog(db_session, CHALLENGES)
        changed = dataclasses.replace(CHALLENGES[0], title="Título nuevo")

        report = sync_catalog(db_session, [changed, *CHALLENGES[1:]])

        assert report == SyncReport(inserted=0, updated=1, unchanged=len(CHALLENGES) - 1)
        db_session.expire_all()
        title = db_session.scalar(select(Challenge.title).where(Challenge.slug == changed.slug))
        assert title == "Título nuevo"

    def test_challenges_missing_from_the_seed_are_kept(self, db_session: Session) -> None:
        add_challenge(db_session, slug="reto-antiguo")

        sync_catalog(db_session, CHALLENGES)

        assert db_session.scalar(select(Challenge).where(Challenge.slug == "reto-antiguo"))

    def test_a_repeated_slug_is_rejected(self, db_session: Session) -> None:
        seed = ChallengeSeed(slug="repetido", title="Repetido", status="draft", sort_order=1)

        with pytest.raises(ValueError, match="repite"):
            sync_catalog(db_session, [seed, seed])

    def test_an_empty_seed_does_nothing(self, db_session: Session) -> None:
        assert sync_catalog(db_session, []) == SyncReport(inserted=0, updated=0, unchanged=0)


def test_pull_ups_safety_asks_to_check_the_bar_holds_your_weight() -> None:
    (pull_ups,) = (seed for seed in CHALLENGES if seed.slug == "dominadas")

    assert pull_ups.safety is not None
    assert any("comprueba que la barra aguanta tu peso" in item.lower() for item in pull_ups.safety)


class TestCompetitiveFieldsOfPlayedChallenges:
    """ADR 0003 §7: un reto ya jugado no cambia sus campos competitivos."""

    def _play(self, db_session: Session, slug: str) -> None:
        challenge = db_session.scalars(select(Challenge).where(Challenge.slug == slug)).one()
        db_session.add(
            Participation(
                user_id=add_profile(db_session),
                challenge_id=challenge.id,
                mode="free",
                max_attempts=challenge.max_attempts or 1,
                metric_kind=challenge.metric_kind or "count",
                better=challenge.better or "higher",
                idempotency_key=new_key(),
            )
        )
        db_session.flush()

    @pytest.mark.parametrize(
        ("field", "value"),
        [
            ("max_attempts", 5),
            ("metric_kind", "time"),
            ("better", "lower"),
            ("league_eligible", False),
            ("time_limit_seconds", 30),
        ],
    )
    def test_changing_a_competitive_field_of_a_played_challenge_is_refused(
        self, db_session: Session, field: str, value: Any
    ) -> None:
        sync_catalog(db_session, CHALLENGES)
        played = next(seed for seed in CHALLENGES if seed.slug == "triples-seguidos")
        self._play(db_session, played.slug)

        changed = dataclasses.replace(played, **{field: value})
        with pytest.raises(CompetitiveFieldChangeError) as error:
            sync_catalog(db_session, [changed])

        assert error.value.changes == {"triples-seguidos": [field]}

    def test_content_of_a_played_challenge_can_still_change(self, db_session: Session) -> None:
        sync_catalog(db_session, CHALLENGES)
        played = next(seed for seed in CHALLENGES if seed.slug == "triples-seguidos")
        self._play(db_session, played.slug)

        report = sync_catalog(db_session, [dataclasses.replace(played, title="Triples")])

        assert report.updated == 1

    def test_competitive_fields_of_unplayed_challenges_can_change(
        self, db_session: Session
    ) -> None:
        sync_catalog(db_session, CHALLENGES)
        unplayed = next(seed for seed in CHALLENGES if seed.slug == "dominadas")

        report = sync_catalog(db_session, [dataclasses.replace(unplayed, max_attempts=3)])

        assert report.updated == 1
