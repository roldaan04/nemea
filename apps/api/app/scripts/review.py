"""Revisión de intentos desde la terminal (Fase 4), hasta que exista el panel de administración.

Usa la BD de la API (`DATABASE_URL`) y, para enlazar los vídeos, Supabase Storage (`SUPABASE_URL`
y `SUPABASE_SECRET_KEY`). Las decisiones quedan registradas con el revisor (`--reviewer`), que
debe ser personal (`grant`).

    uv run python -m app.scripts.review grant <user_id> validator|admin
    uv run python -m app.scripts.review revoke <user_id>
    uv run python -m app.scripts.review pending [--limit 20]
    uv run python -m app.scripts.review validate <attempt_id> --reviewer <user_id> [--value N]
    uv run python -m app.scripts.review reject <attempt_id> --reviewer <user_id> --reason "..."
"""

import argparse
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.core.config import DatabaseSettings, get_settings
from app.core.database import create_db_engine, create_session_factory
from app.core.errors import AppError
from app.core.supabase_storage import HttpSupabaseStorage
from app.modules.profiles.models import Profile
from app.modules.review import audit, service
from app.modules.review.models import StaffMember


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="review", description="Revisión de intentos por vídeo")
    commands = parser.add_subparsers(dest="command", required=True)
    grant = commands.add_parser("grant", help="Conceder rol de revisor")
    grant.add_argument("user_id", type=uuid.UUID)
    grant.add_argument("role", choices=service.STAFF_ROLES)
    revoke = commands.add_parser("revoke", help="Retirar rol de revisor")
    revoke.add_argument("user_id", type=uuid.UUID)
    pending = commands.add_parser("pending", help="Ver la cola de intentos por validar")
    pending.add_argument("--limit", type=int, default=20)
    validate = commands.add_parser("validate", help="Validar un intento")
    validate.add_argument("attempt_id", type=uuid.UUID)
    validate.add_argument("--reviewer", type=uuid.UUID, required=True)
    validate.add_argument("--value", type=int, default=None)
    reject = commands.add_parser("reject", help="Rechazar un intento")
    reject.add_argument("attempt_id", type=uuid.UUID)
    reject.add_argument("--reviewer", type=uuid.UUID, required=True)
    reject.add_argument("--reason", required=True)
    return parser


def run(argv: Sequence[str] | None = None) -> str:
    """Ejecuta un comando y devuelve el texto a mostrar (testeable sin capturar stdout)."""
    args = _parser().parse_args(argv)
    engine = create_db_engine(DatabaseSettings().database_url)
    try:
        with create_session_factory(engine)() as session:
            return _dispatch(session, args)
    except AppError as exc:
        return f"Error: {exc.message} ({exc.code})"
    finally:
        engine.dispose()


def _dispatch(session: Session, args: argparse.Namespace) -> str:
    commands = {
        "grant": _grant,
        "revoke": _revoke,
        "pending": _pending,
        "validate": _validate,
        "reject": _reject,
    }
    return commands[args.command](session, args)


def _grant(session: Session, args: argparse.Namespace) -> str:
    if session.get(Profile, args.user_id) is None:
        return "Error: ese usuario no tiene perfil."
    member = session.get(StaffMember, args.user_id)
    if member is None:
        session.add(StaffMember(user_id=args.user_id, role=args.role))
    else:
        member.role = args.role
    audit.record(
        session, None, "staff_granted", target_user_id=args.user_id, details={"role": args.role}
    )
    session.commit()
    return f"Rol {args.role} concedido a {args.user_id}."


def _revoke(session: Session, args: argparse.Namespace) -> str:
    member = session.get(StaffMember, args.user_id)
    if member is not None:
        session.delete(member)
        audit.record(session, None, "staff_revoked", target_user_id=args.user_id)
        session.commit()
    return f"Rol retirado a {args.user_id}."


def _pending(session: Session, args: argparse.Namespace) -> str:
    settings = get_settings()
    storage = HttpSupabaseStorage(
        settings.supabase_url, settings.supabase_secret_key, settings.attempt_videos_bucket
    )
    queue = service.pending_queue(session, limit=args.limit, storage=storage, reviewer=None)
    if not queue.items:
        return "No hay intentos pendientes."
    return "\n".join(
        f"{item.attempt_id} · @{item.username} · {item.challenge_title} · "
        f"intento {item.number} · declara {item.declared_value} · "
        f"{item.video_url or 'sin vídeo'}"
        for item in queue.items
    )


def _validate(session: Session, args: argparse.Namespace) -> str:
    reviewer = service.require_staff(session, args.reviewer)
    result = service.validate_attempt(
        session,
        reviewer,
        args.attempt_id,
        value=args.value,
        now=datetime.now(UTC),
        business_timezone=ZoneInfo(get_settings().business_timezone),
    )
    return (
        f"Validado con {result.validated_value}. "
        f"Mejor resultado: {result.participation_best_result}."
    )


def _reject(session: Session, args: argparse.Namespace) -> str:
    reviewer = service.require_staff(session, args.reviewer)
    result = service.reject_attempt(
        session, reviewer, args.attempt_id, reason=args.reason, now=datetime.now(UTC)
    )
    return f"Rechazado: {result.rejection_reason}"


def main() -> None:
    print(run())  # noqa: T201 - salida de un script de CLI


if __name__ == "__main__":
    main()
