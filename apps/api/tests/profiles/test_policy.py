"""Reglas puras del perfil: username, nombres reservados, nombre visible, edad y plazos."""

from datetime import UTC, date, datetime, timedelta

import pytest

from app.modules.profiles import policy
from app.modules.profiles.policy import UsernameProblem
from app.modules.profiles.reserved import has_reserved_word, is_reserved


class TestUsernameFormat:
    @pytest.mark.parametrize("username", ["ana", "ana_garcia", "a.b", "user123", "x" * 20, "_ana_"])
    def test_valid(self, username: str) -> None:
        assert policy.username_problem(username) is None

    @pytest.mark.parametrize(
        "username",
        [
            "ab",  # demasiado corto
            "x" * 21,  # demasiado largo
            "ana garcía",  # espacio y tilde
            "Ana",  # mayúscula (se normaliza antes de validar)
            "ana-garcia",  # guion
            ".ana",  # punto inicial
            "ana.",  # punto final
            "ana..garcia",  # puntos seguidos
            "ana😀",
        ],
    )
    def test_invalid(self, username: str) -> None:
        assert policy.username_problem(username) is UsernameProblem.INVALID

    def test_normalizes_to_lowercase_and_trims(self) -> None:
        assert policy.normalize_username("  AnA_Garcia ") == "ana_garcia"


class TestReservedUsernames:
    @pytest.mark.parametrize(
        "username",
        [
            # coincidencias exactas
            "admin",
            "nemea",
            "soporte",
            "support",
            "staff",
            # empiezan por un término reservado (seguido de separador o dígito)
            "admin_juan",
            "nemea.oficial",
            "nemea2",
            "soporte_es",
            # acaban por un término reservado (precedido de separador o dígito)
            "juan_admin",
            "equipo.nemea",
            "x1soporte",
        ],
    )
    def test_blocked(self, username: str) -> None:
        assert is_reserved(username)
        assert policy.username_problem(username) is UsernameProblem.RESERVED

    @pytest.mark.parametrize(
        "username",
        ["administrativo", "nemeafan", "juanadmin", "soportero", "madmin_x", "lanemea"],
    )
    def test_allowed_when_term_is_only_part_of_a_word(self, username: str) -> None:
        assert not is_reserved(username)
        assert policy.username_problem(username) is None


class TestDisplayName:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [("  Ana García ", "Ana García"), ("Jose 🏀", "Jose 🏀"), ("x" * 30, "x" * 30)],
    )
    def test_valid_names_are_trimmed(self, raw: str, expected: str) -> None:
        assert policy.normalize_display_name(raw) == expected

    @pytest.mark.parametrize(
        "raw",
        ["", "   ", "x" * 31, "Ana\u200bGarcía", "Ana\nGarcía", "Ana\u202eGarcía", "a\x00"],
    )
    def test_rejects_empty_long_and_invisible_characters(self, raw: str) -> None:
        assert policy.normalize_display_name(raw) is None


class TestDisplayNameReservedTerms:
    """Decisión (2026-11-08): el nombre visible no usa términos reservados como palabra."""

    @pytest.mark.parametrize(
        "name",
        [
            "NEMEA Oficial",
            "Soporte",
            "Admin",
            "Juan (admin)",
            "Equipo nemea",
            "nemea2",
            "Sopórte técnico",  # las tildes no esquivan el bloqueo
            "ＮＥＭＥＡ",  # NEMEA en ancho completo
        ],
    )
    def test_blocked(self, name: str) -> None:
        assert has_reserved_word(name)

    @pytest.mark.parametrize(
        "name", ["Ana García", "Administrativo Pepe", "Nemeafan", "Soportero", "Jose 🏀"]
    )
    def test_allowed_when_term_is_only_part_of_a_word(self, name: str) -> None:
        assert not has_reserved_word(name)


class TestAge:
    TODAY = date(2026, 11, 5)

    @pytest.mark.parametrize(
        ("birth_date", "expected_age"),
        [
            (date(2012, 11, 5), 14),  # cumple hoy
            (date(2012, 11, 6), 13),  # cumple mañana
            (date(2012, 11, 4), 14),
            (date(1990, 1, 1), 36),
        ],
    )
    def test_age_on(self, birth_date: date, expected_age: int) -> None:
        assert policy.age_on(birth_date, self.TODAY) == expected_age

    def test_leap_day_birthday_counts_from_march_first(self) -> None:
        born = date(2012, 2, 29)

        assert policy.age_on(born, date(2026, 2, 28)) == 13
        assert policy.age_on(born, date(2026, 3, 1)) == 14

    def test_minimum_age_boundary(self) -> None:
        assert policy.meets_minimum_age(date(2012, 11, 5), self.TODAY)
        assert not policy.meets_minimum_age(date(2012, 11, 6), self.TODAY)

    @pytest.mark.parametrize("birth_date", [date(2026, 11, 6), date(1900, 1, 1)])
    def test_implausible_birth_dates(self, birth_date: date) -> None:
        assert not policy.is_plausible_birth_date(birth_date, self.TODAY)


class TestUsernameChangeCooldown:
    NOW = datetime(2026, 11, 5, 12, tzinfo=UTC)

    def test_first_change_is_always_allowed(self) -> None:
        assert policy.username_change_available_at(None, self.NOW) is None

    def test_blocked_inside_the_cooldown(self) -> None:
        changed_at = self.NOW - timedelta(days=29)

        assert policy.username_change_available_at(changed_at, self.NOW) == changed_at + timedelta(
            days=30
        )

    def test_allowed_after_the_cooldown(self) -> None:
        changed_at = self.NOW - timedelta(days=30)

        assert policy.username_change_available_at(changed_at, self.NOW) is None
