"""La BD garantiza la integridad del catálogo aunque el código o el seed se equivoquen."""

from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from tests.challenges.factories import add_challenge, draft_fields


def test_a_draft_only_needs_slug_and_title(db_session: Session) -> None:
    challenge = add_challenge(db_session, slug="precision", title="Precisión", **draft_fields())

    assert challenge.discipline is None


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"safety": None}, id="published-without-safety"),
        pytest.param({"safety": []}, id="published-with-empty-safety"),
        pytest.param({"warm_up": []}, id="published-with-empty-warm-up"),
        pytest.param({"metric_kind": None}, id="published-without-metric"),
        pytest.param({"image_path": None}, id="published-without-image"),
        pytest.param({**draft_fields(), "status": "archived"}, id="archived-incomplete"),
        pytest.param({"max_attempts": 0}, id="zero-attempts"),
        pytest.param({"entry_cost_coins": -1}, id="negative-cost"),
        pytest.param({"diamonds_min": 50, "diamonds_max": 10}, id="inverted-diamonds"),
        pytest.param({"diamonds_min": -1}, id="negative-diamonds"),
        pytest.param({"difficulty": "extreme"}, id="unknown-difficulty"),
        pytest.param({"metric_kind": "distance"}, id="unknown-metric"),
        pytest.param({"better": "max"}, id="unknown-better"),
        pytest.param({"discipline": "Baloncesto"}, id="discipline-not-a-code"),
        pytest.param({"status": "hidden"}, id="unknown-status"),
        pytest.param({"slug": "Mal Slug"}, id="slug-format"),
        pytest.param({"slug": "-reto"}, id="slug-leading-dash"),
        pytest.param({"title": ""}, id="empty-title"),
        pytest.param({"time_limit_seconds": 0}, id="zero-time-limit"),
        pytest.param({"image_path": "/challenges/x.jpg"}, id="absolute-image-path"),
        pytest.param({"image_path": "challenges/../x.jpg"}, id="image-path-traversal"),
        pytest.param({"image_path": "challenges/x.gif"}, id="image-extension"),
        pytest.param({"featured_rank": 0}, id="featured-rank-zero"),
    ],
)
def test_invalid_challenges_are_rejected(db_session: Session, overrides: dict[str, Any]) -> None:
    with pytest.raises(IntegrityError):
        add_challenge(db_session, **overrides)


def test_a_draft_cannot_be_featured(db_session: Session) -> None:
    with pytest.raises(IntegrityError):
        add_challenge(db_session, title="Borrador", featured_rank=1, **draft_fields())


def test_two_challenges_cannot_share_a_featured_position(db_session: Session) -> None:
    add_challenge(db_session, featured_rank=1)

    with pytest.raises(IntegrityError):
        add_challenge(db_session, featured_rank=1)


def test_slug_is_unique(db_session: Session) -> None:
    add_challenge(db_session, slug="dominadas")

    with pytest.raises(IntegrityError):
        add_challenge(db_session, slug="dominadas")
