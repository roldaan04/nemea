"""Casos de uso del perfil. No conoce HTTP: recibe sesión, usuario, datos y el instante actual.

Las garantías de unicidad las da la BD (índice único de username, PK de profiles); el servicio
traduce las violaciones de constraint a errores de dominio, incluidas las carreras.
"""

import uuid
from dataclasses import dataclass
from datetime import date, datetime

import structlog
from psycopg import errors as pg_errors
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.auth import AuthenticatedUser
from app.core.supabase_admin import SupabaseAdmin
from app.modules.profiles import policy
from app.modules.profiles.errors import (
    AccountDeletedError,
    AgeRequirementNotMetError,
    BirthDateInvalidError,
    DisplayNameInvalidError,
    DisplayNameReservedError,
    ProfileAlreadyExistsError,
    ProfileNotFoundError,
    TermsNotAcceptedError,
    TermsOutdatedError,
    UsernameChangeTooSoonError,
    UsernameInvalidError,
    UsernameReservedError,
    UsernameTakenError,
)
from app.modules.profiles.models import AccountDeletion, Profile
from app.modules.profiles.reserved import has_reserved_word
from app.modules.profiles.schemas import (
    MeResponse,
    ProfileCreate,
    ProfileUpdate,
    UsernameAvailability,
)

logger = structlog.get_logger(__name__)

_USERNAME_UNIQUE_CONSTRAINT = "uq_profiles_username"
# Espacio de nombres de los locks consultivos del ciclo de vida de la cuenta (crear / borrar).
_ACCOUNT_LOCK_NAMESPACE = 1001


@dataclass(frozen=True, slots=True)
class Clock:
    """Instante actual (UTC) y fecha de hoy en la zona de negocio, fijados por petición."""

    now: datetime
    today: date


def to_me_response(profile: Profile, user: AuthenticatedUser, now: datetime) -> MeResponse:
    return MeResponse(
        id=profile.id,
        email=user.email,
        username=profile.username,
        display_name=profile.display_name,
        avatar_url=profile.avatar_url,
        marketing_opt_in=profile.marketing_opt_in,
        terms_version=profile.terms_version,
        created_at=profile.created_at,
        username_change_available_at=policy.username_change_available_at(
            profile.username_changed_at, now
        ),
    )


def get_profile(session: Session, user_id: uuid.UUID) -> Profile:
    """Perfil del usuario. Lanza `ProfileNotFoundError` si aún no lo ha creado."""
    profile = session.get(Profile, user_id)
    if profile is None:
        raise ProfileNotFoundError
    return profile


def create_profile(
    session: Session, user: AuthenticatedUser, data: ProfileCreate, clock: Clock
) -> tuple[Profile, bool]:
    """Crea el perfil tras el registro. Idempotente.

    Devuelve `(perfil, creado)`. Repetir la llamada con el mismo username devuelve el perfil
    existente con `creado=False` (doble toque, reintento de red); con otro username, 409.
    """
    username = policy.normalize_username(data.username)
    _lock_account(session, user.id)
    if session.get(AccountDeletion, user.id) is not None:
        raise AccountDeletedError
    existing = session.get(Profile, user.id)
    if existing is not None:
        return _idempotent_result(existing, username)

    _validate_username(username)
    display_name = _validated_display_name(data.display_name)
    _validate_birth_date(data.birth_date, clock.today)
    _validate_terms(data)

    profile = Profile(
        id=user.id,
        username=username,
        display_name=display_name,
        birth_date=data.birth_date,
        terms_version=data.terms_version,
        terms_accepted_at=clock.now,
        marketing_opt_in=data.marketing_opt_in,
        marketing_opt_in_updated_at=clock.now,
    )
    session.add(profile)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if _is_username_conflict(exc):
            raise UsernameTakenError from exc
        # Dos creaciones simultáneas del mismo usuario: gana la primera.
        winner = session.get(Profile, user.id)
        if winner is None:
            raise
        return _idempotent_result(winner, username)
    # Carga los valores que pone la BD (created_at, updated_at).
    session.refresh(profile)
    logger.info("profile_created", marketing_opt_in=data.marketing_opt_in)
    return profile, True


def update_profile(
    session: Session, user_id: uuid.UUID, data: ProfileUpdate, clock: Clock
) -> Profile:
    """Edición parcial del perfil propio (username, nombre visible, consentimiento comercial)."""
    profile = get_profile(session, user_id)

    if data.display_name is not None:
        profile.display_name = _validated_display_name(data.display_name)

    if data.marketing_opt_in is not None and data.marketing_opt_in != profile.marketing_opt_in:
        profile.marketing_opt_in = data.marketing_opt_in
        profile.marketing_opt_in_updated_at = clock.now

    if data.username is not None:
        username = policy.normalize_username(data.username)
        if username != profile.username:
            available_at = policy.username_change_available_at(
                profile.username_changed_at, clock.now
            )
            if available_at is not None:
                raise UsernameChangeTooSoonError(available_at)
            _validate_username(username)
            profile.username = username
            profile.username_changed_at = clock.now

    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if _is_username_conflict(exc):
            raise UsernameTakenError from exc
        raise
    session.refresh(profile)
    return profile


def check_username(session: Session, raw_username: str) -> UsernameAvailability:
    """Disponibilidad de un username. Solo informa: la reserva real ocurre al guardar."""
    username = policy.normalize_username(raw_username)
    problem = policy.username_problem(username)
    if problem is not None:
        return UsernameAvailability(username=username, available=False, reason=problem)
    taken = session.scalar(select(Profile.id).where(Profile.username == username)) is not None
    return UsernameAvailability(
        username=username, available=not taken, reason="taken" if taken else None
    )


def delete_account(
    session: Session, user_id: uuid.UUID, admin: SupabaseAdmin, clock: Clock
) -> None:
    """Borra la cuenta: perfil + usuario de Supabase Auth. Idempotente.

    1. En la transacción, con el lock de cuenta del usuario (una creación de perfil simultánea
       espera y después ve la lápida): lápida y borrado del perfil.
    2. Antes de confirmar, se borra el usuario en Supabase Auth. Si falla, se deshace todo y el
       usuario puede reintentar.
    3. Si Supabase borró el usuario pero la BD no confirma, Auth no se puede deshacer: se registra
       `account_deletion_incomplete` (con el `user_id`) para limpiarlo y se propaga el error.
       Un reintento con el token aún vigente completa el borrado (ADR 0002 §5).
    En fases futuras, cada módulo con datos del usuario añadirá aquí su borrado o anonimización.
    """
    _lock_account(session, user_id)
    if session.get(AccountDeletion, user_id) is None:
        session.add(AccountDeletion(user_id=user_id, deleted_at=clock.now))
    profile = session.get(Profile, user_id)
    if profile is not None:
        session.delete(profile)
    session.flush()
    try:
        admin.delete_user(user_id)
    except Exception:
        session.rollback()
        raise
    try:
        session.commit()
    except Exception:
        logger.error("account_deletion_incomplete", user_id=str(user_id))
        raise
    logger.info("account_deleted")


def _lock_account(session: Session, user_id: uuid.UUID) -> None:
    """Serializa la creación del perfil y el borrado de la cuenta de un mismo usuario.

    Lock consultivo de transacción: se libera solo al confirmar o deshacer. Dos usuarios cuyo
    `hashtext` coincida solo se esperan entre sí; nunca se bloquean datos de otro.
    """
    session.execute(
        text("SELECT pg_advisory_xact_lock(:namespace, hashtext(:user_id))"),
        {"namespace": _ACCOUNT_LOCK_NAMESPACE, "user_id": str(user_id)},
    )


def _idempotent_result(existing: Profile, requested_username: str) -> tuple[Profile, bool]:
    if existing.username != requested_username:
        raise ProfileAlreadyExistsError
    return existing, False


def _validate_username(username: str) -> None:
    problem = policy.username_problem(username)
    if problem is policy.UsernameProblem.INVALID:
        raise UsernameInvalidError
    if problem is policy.UsernameProblem.RESERVED:
        raise UsernameReservedError


def _validated_display_name(raw: str) -> str:
    name = policy.normalize_display_name(raw)
    if name is None:
        raise DisplayNameInvalidError
    if has_reserved_word(name):
        raise DisplayNameReservedError
    return name


def _validate_birth_date(birth_date: date, today: date) -> None:
    # Regla decidida (decisiones-pendientes #15): edad mínima validada en la API, no solo en la app.
    if not policy.is_plausible_birth_date(birth_date, today):
        raise BirthDateInvalidError
    if not policy.meets_minimum_age(birth_date, today):
        raise AgeRequirementNotMetError


def _validate_terms(data: ProfileCreate) -> None:
    if not data.terms_accepted:
        raise TermsNotAcceptedError
    if data.terms_version != policy.CURRENT_TERMS_VERSION:
        raise TermsOutdatedError


def _is_username_conflict(exc: IntegrityError) -> bool:
    cause = exc.orig
    return (
        isinstance(cause, pg_errors.UniqueViolation)
        and cause.diag.constraint_name == _USERNAME_UNIQUE_CONSTRAINT
    )
