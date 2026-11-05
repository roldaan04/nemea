"""Mapeo modelo → contrato: un reto publicado incompleto es un fallo interno, no un 200 roto."""

import pytest

from app.modules.challenges.errors import IncompleteChallengeError
from app.modules.challenges.service import media_base_url, to_summary
from tests.challenges.factories import build_challenge


def test_image_url_is_built_from_the_public_bucket() -> None:
    challenge = build_challenge(image_path="challenges/dominadas.jpg")

    summary = to_summary(
        challenge, media_base_url("https://x.supabase.co/storage/v1/object/public")
    )

    assert summary.image_url == (
        "https://x.supabase.co/storage/v1/object/public/challenge-media/challenges/dominadas.jpg"
    )


@pytest.mark.parametrize("overrides", [{"discipline": None}, {"better": "sideways"}])
def test_an_incomplete_published_challenge_raises(overrides: dict[str, object]) -> None:
    with pytest.raises(IncompleteChallengeError):
        to_summary(build_challenge(**overrides), "https://media")
