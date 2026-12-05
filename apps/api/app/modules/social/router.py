"""Endpoints sociales (Fase 7): amigos, solicitudes, invitaciones, bloqueos, grupos y rankings
de círculo. Las reglas viven en `friends`, `groups` y `standing`."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, BackgroundTasks, Depends, Path, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.database import get_db
from app.core.errors import error_responses
from app.core.rate_limit import RateLimit
from app.modules.notifications.delivery import schedule_push
from app.modules.ranking.router import SEASON_ID_PATTERN, ranking_entry, season_response
from app.modules.ranking.schemas import RankingResponse, SeasonResponse
from app.modules.ranking.seasons import current_season, season_by_id
from app.modules.ranking.service import RankingRow, row_ahead
from app.modules.social import friends, group_invites, groups, players, standing
from app.modules.social.schemas import (
    BlockCreate,
    BlockList,
    FriendList,
    FriendProfile,
    FriendRequestCreate,
    FriendRequests,
    FriendshipResult,
    GroupCreate,
    GroupDetail,
    GroupInvitePreview,
    GroupInvitesCreate,
    GroupInvitesResult,
    GroupList,
    GroupUpdate,
    InviteCode,
    InviteCodeInput,
    PlayerProfile,
)

router = APIRouter(tags=["social"])
DbSession = Annotated[Session, Depends(get_db)]

CIRCLE_DEFAULT_LIMIT = 50
CIRCLE_MAX_LIMIT = 100
_request_limit = RateLimit("friend_request", limit=20, window_seconds=3600)
_invite_limit = RateLimit("invite_redeem", limit=20, window_seconds=600)
_group_write_limit = RateLimit("group_write", limit=20, window_seconds=600)


def get_now() -> datetime:
    return datetime.now(UTC)


def get_business_timezone(request: Request) -> ZoneInfo:
    return ZoneInfo(request.app.state.settings.business_timezone)


Now = Annotated[datetime, Depends(get_now)]
BusinessTimezone = Annotated[ZoneInfo, Depends(get_business_timezone)]
Scope = Annotated[str, Query(pattern="^(season|all_time)$")]
SeasonParam = Annotated[str | None, Query(pattern=SEASON_ID_PATTERN)]
Limit = Annotated[int, Query(ge=1, le=CIRCLE_MAX_LIMIT)]


def _no_content() -> Response:
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Amigos ---------------------------------------------------------------------------------


@router.get(
    "/friends",
    summary="Tus amigos",
    response_model=FriendList,
    responses=error_responses(401),
)
def get_friends(user: CurrentUser, session: DbSession) -> FriendList:
    return friends.list_friends(session, user.id)


@router.get(
    "/friends/requests",
    summary="Solicitudes de amistad pendientes",
    response_model=FriendRequests,
    responses=error_responses(401),
)
def get_friend_requests(user: CurrentUser, session: DbSession) -> FriendRequests:
    return friends.list_requests(session, user.id)


@router.post(
    "/friends/requests",
    summary="Enviar solicitud de amistad",
    description="Por nombre de usuario exacto (no hay buscador). Si esa persona ya te la había "
    "enviado, quedáis como amigos.",
    response_model=FriendshipResult,
    responses=error_responses(401, 404, 409, 422, 429),
    dependencies=[Depends(_request_limit)],
)
def send_friend_request(
    *,
    body: FriendRequestCreate,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    request: Request,
    tasks: BackgroundTasks,
) -> FriendshipResult:
    result = friends.send_request(session, user.id, body.username, now=now)
    schedule_push(tasks, request)
    return result


@router.post(
    "/friends/requests/{user_id}/accept",
    summary="Aceptar solicitud de amistad",
    response_model=FriendshipResult,
    responses=error_responses(401, 404),
)
def accept_friend_request(
    *,
    user_id: uuid.UUID,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    request: Request,
    tasks: BackgroundTasks,
) -> FriendshipResult:
    result = friends.accept_request(session, user.id, user_id, now=now)
    schedule_push(tasks, request)
    return result


@router.delete(
    "/friends/requests/{user_id}",
    summary="Rechazar o cancelar solicitud",
    responses=error_responses(401, 404),
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def drop_friend_request(user_id: uuid.UUID, user: CurrentUser, session: DbSession) -> Response:
    friends.drop_request(session, user.id, user_id)
    return _no_content()


@router.delete(
    "/friends/{user_id}",
    summary="Quitar amigo",
    description="Idempotente.",
    responses=error_responses(401),
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def remove_friend(user_id: uuid.UUID, user: CurrentUser, session: DbSession) -> Response:
    friends.remove_friend(session, user.id, user_id)
    return _no_content()


@router.get(
    "/players/by-username/{username}",
    summary="Perfil de un jugador por su nombre de usuario",
    description="Para abrir un perfil desde un ranking (ADR 0011). Cualquiera ve nivel, puntos, "
    "de dónde salen (reto, marca validada, puesto) y récords; lo que juega esta semana "
    "(`in_play`), solo tú, sus amigos y sus compañeros de grupo. Con un bloqueo en cualquier "
    "sentido, 404. Nunca vídeos.",
    response_model=PlayerProfile,
    responses=error_responses(401, 404, 422),
)
def get_player_by_username(
    username: Annotated[str, Path(min_length=1, max_length=30)],
    user: CurrentUser,
    session: DbSession,
    now: Now,
    tz: BusinessTimezone,
) -> PlayerProfile:
    target = players.find_player(session, username=username)
    return players.player_profile(
        session,
        user.id,
        target,
        season_id=current_season(now, tz).id,
        now=now,
        business_timezone=tz,
    )


@router.get(
    "/players/{user_id}",
    summary="Perfil de un jugador",
    description="Igual que `/players/by-username/{username}`, por identificador (amigos, "
    "miembros de grupo, avisos).",
    response_model=PlayerProfile,
    responses=error_responses(401, 404, 422),
)
def get_player(
    user_id: uuid.UUID, user: CurrentUser, session: DbSession, now: Now, tz: BusinessTimezone
) -> PlayerProfile:
    target = players.find_player(session, user_id=user_id)
    return players.player_profile(
        session,
        user.id,
        target,
        season_id=current_season(now, tz).id,
        now=now,
        business_timezone=tz,
    )


@router.get(
    "/friends/{user_id}",
    deprecated=True,
    summary="Perfil de un amigo o de quien te ha pedido amistad",
    description="Nivel, puntos de la temporada actual e históricos y récords validados. Nunca "
    "vídeos. También para quien te ha enviado una solicitud pendiente (`relationship`), para "
    "que decidas si aceptas; una solicitud que tú has enviado no da acceso.",
    response_model=FriendProfile,
    responses=error_responses(401, 404),
)
def get_friend_profile(
    user_id: uuid.UUID, user: CurrentUser, session: DbSession, now: Now, tz: BusinessTimezone
) -> FriendProfile:
    season_id = current_season(now, tz).id
    return standing.friend_profile(session, user.id, user_id, season_id=season_id)


@router.get(
    "/me/invite-code",
    summary="Tu código de invitación",
    description="Quien abra tu enlace queda como amigo tuyo directamente.",
    response_model=InviteCode,
    responses=error_responses(401),
)
def get_invite_code(user: CurrentUser, session: DbSession, now: Now) -> InviteCode:
    return friends.get_invite(session, user.id, now=now)


@router.post(
    "/me/invite-code/rotate",
    summary="Regenerar tu código de invitación",
    description="El enlace anterior deja de funcionar.",
    response_model=InviteCode,
    responses=error_responses(401, 429),
    dependencies=[Depends(_invite_limit)],
)
def rotate_invite_code(user: CurrentUser, session: DbSession, now: Now) -> InviteCode:
    return friends.rotate_invite(session, user.id, now=now)


@router.post(
    "/friends/invites",
    summary="Usar una invitación de amistad",
    response_model=FriendshipResult,
    responses=error_responses(401, 404, 422, 429),
    dependencies=[Depends(_invite_limit)],
)
def redeem_friend_invite(
    *,
    body: InviteCodeInput,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    request: Request,
    tasks: BackgroundTasks,
) -> FriendshipResult:
    result = friends.accept_invite(session, user.id, body.code, now=now)
    schedule_push(tasks, request)
    return result


# --- Bloqueos -------------------------------------------------------------------------------


@router.get(
    "/blocks",
    summary="Usuarios bloqueados",
    response_model=BlockList,
    responses=error_responses(401),
)
def get_blocks(user: CurrentUser, session: DbSession) -> BlockList:
    return friends.list_blocks(session, user.id)


@router.post(
    "/blocks",
    summary="Bloquear a un usuario",
    description="Borra la amistad o solicitud entre ambos y deja de haber solicitudes y avisos "
    "entre vosotros. Idempotente.",
    responses=error_responses(401, 404, 422),
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def block_user(body: BlockCreate, user: CurrentUser, session: DbSession, now: Now) -> Response:
    friends.block(session, user.id, body.user_id, now=now)
    return _no_content()


@router.delete(
    "/blocks/{user_id}",
    summary="Desbloquear",
    description="No restaura la amistad. Idempotente.",
    responses=error_responses(401),
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def unblock_user(user_id: uuid.UUID, user: CurrentUser, session: DbSession) -> Response:
    friends.unblock(session, user.id, user_id)
    return _no_content()


# --- Grupos ---------------------------------------------------------------------------------


@router.get(
    "/groups", summary="Tus grupos", response_model=GroupList, responses=error_responses(401)
)
def get_groups(user: CurrentUser, session: DbSession) -> GroupList:
    return groups.list_groups(session, user.id)


@router.post(
    "/groups",
    summary="Crear grupo",
    status_code=status.HTTP_201_CREATED,
    response_model=GroupDetail,
    responses=error_responses(401, 409, 422, 429),
    dependencies=[Depends(_group_write_limit)],
)
def create_group(body: GroupCreate, user: CurrentUser, session: DbSession, now: Now) -> GroupDetail:
    return groups.create_group(session, user.id, body.name, now=now)


@router.get(
    "/groups/invites/{code}",
    summary="Ver un grupo antes de unirte",
    response_model=GroupInvitePreview,
    responses=error_responses(401, 404, 429),
    dependencies=[Depends(_invite_limit)],
)
def preview_group_invite(
    code: Annotated[str, Path(min_length=8, max_length=12)], user: CurrentUser, session: DbSession
) -> GroupInvitePreview:
    return groups.preview_invite(session, user.id, code)


@router.post(
    "/groups/join",
    summary="Unirte a un grupo con su código",
    description="Idempotente si ya eres miembro.",
    response_model=GroupDetail,
    responses=error_responses(401, 404, 409, 422, 429),
    dependencies=[Depends(_invite_limit)],
)
def join_group(
    *,
    body: InviteCodeInput,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    request: Request,
    tasks: BackgroundTasks,
) -> GroupDetail:
    result = groups.join_group(session, user.id, body.code, now=now)
    schedule_push(tasks, request)
    return result


@router.get(
    "/groups/{group_id}",
    summary="Detalle de un grupo",
    response_model=GroupDetail,
    responses=error_responses(401, 404),
)
def get_group(group_id: uuid.UUID, user: CurrentUser, session: DbSession) -> GroupDetail:
    return groups.group_detail(session, user.id, group_id)


@router.patch(
    "/groups/{group_id}",
    summary="Renombrar grupo",
    response_model=GroupDetail,
    responses=error_responses(401, 403, 404, 422),
)
def rename_group(
    group_id: uuid.UUID, body: GroupUpdate, user: CurrentUser, session: DbSession
) -> GroupDetail:
    return groups.rename_group(session, user.id, group_id, body.name)


@router.delete(
    "/groups/{group_id}",
    summary="Borrar grupo",
    responses=error_responses(401, 403, 404),
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def delete_group(group_id: uuid.UUID, user: CurrentUser, session: DbSession) -> Response:
    groups.delete_group(session, user.id, group_id)
    return _no_content()


@router.post(
    "/groups/{group_id}/leave",
    summary="Salir del grupo",
    description="Si eres quien lo creó, pasa al miembro más antiguo; si no queda nadie, se borra.",
    responses=error_responses(401, 404),
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def leave_group(group_id: uuid.UUID, user: CurrentUser, session: DbSession) -> Response:
    groups.leave_group(session, user.id, group_id)
    return _no_content()


@router.delete(
    "/groups/{group_id}/members/{user_id}",
    summary="Expulsar a un miembro",
    description="Puede volver a entrar con el código: regenéralo si no quieres que vuelva.",
    responses=error_responses(401, 403, 404, 409),
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def remove_group_member(
    group_id: uuid.UUID, user_id: uuid.UUID, user: CurrentUser, session: DbSession
) -> Response:
    groups.remove_member(session, user.id, group_id, user_id)
    return _no_content()


@router.post(
    "/groups/{group_id}/invites",
    summary="Invitar a amigos al grupo",
    description="Cada amigo recibe un aviso con el enlace del grupo para entrar con «Unirme». "
    "Solo amigos que aún no son miembros; un aviso por persona y código.",
    response_model=GroupInvitesResult,
    responses=error_responses(401, 404, 422, 429),
    dependencies=[Depends(_group_write_limit)],
)
def invite_to_group(
    *,
    group_id: uuid.UUID,
    body: GroupInvitesCreate,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    request: Request,
    tasks: BackgroundTasks,
) -> GroupInvitesResult:
    result = group_invites.invite_friends(session, user.id, group_id, body.user_ids, now=now)
    schedule_push(tasks, request)
    return result


@router.post(
    "/groups/{group_id}/invite-code/rotate",
    summary="Regenerar el código del grupo",
    response_model=GroupDetail,
    responses=error_responses(401, 403, 404, 429),
    dependencies=[Depends(_group_write_limit)],
)
def rotate_group_code(group_id: uuid.UUID, user: CurrentUser, session: DbSession) -> GroupDetail:
    return groups.rotate_code(session, user.id, group_id)


# --- Rankings de círculo (R19) --------------------------------------------------------------


@router.get(
    "/rankings/friends",
    summary="Ranking con tus amigos",
    description="Tú y tus amigos con los mismos puntos de Liga (R19), incluidos quienes aún no "
    "puntúan. `scope=season` (por defecto la actual) o `all_time`.",
    response_model=RankingResponse,
    responses=error_responses(401, 422),
)
def get_friends_ranking(
    *,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    tz: BusinessTimezone,
    scope: Scope = "season",
    season: SeasonParam = None,
    limit: Limit = CIRCLE_DEFAULT_LIMIT,
) -> RankingResponse:
    window = _season(scope, season, now, tz)
    rows = standing.friends_ranking(session, user.id, window.id if window else None)
    return _circle_response(window, rows, user.id, limit)


@router.get(
    "/groups/{group_id}/ranking",
    summary="Ranking del grupo",
    description="Todos los miembros con los mismos puntos de Liga (R19).",
    response_model=RankingResponse,
    responses=error_responses(401, 404, 422),
)
def get_group_ranking(
    *,
    group_id: uuid.UUID,
    user: CurrentUser,
    session: DbSession,
    now: Now,
    tz: BusinessTimezone,
    scope: Scope = "season",
    season: SeasonParam = None,
    limit: Limit = CIRCLE_DEFAULT_LIMIT,
) -> RankingResponse:
    window = _season(scope, season, now, tz)
    rows = standing.group_ranking(session, user.id, group_id, window.id if window else None)
    return _circle_response(window, rows, user.id, limit)


@dataclass(frozen=True, slots=True)
class _Window:
    """Temporada pedida con su respuesta ya formada (`None` = histórico)."""

    id: str
    response: SeasonResponse


def _season(scope: str, season: str | None, now: datetime, tz: ZoneInfo) -> _Window | None:
    if scope == "all_time":
        return None
    window = current_season(now, tz) if season is None else season_by_id(season, tz)
    return _Window(window.id, season_response(window, now))


def _circle_response(
    window: _Window | None, rows: list[RankingRow], me: uuid.UUID, limit: int
) -> RankingResponse:
    mine = next((row for row in rows if row.user_id == me), None)
    ahead = row_ahead(rows, mine) if mine is not None else None
    return RankingResponse(
        season=window.response if window else None,
        entries=[ranking_entry(row, me) for row in rows[:limit]],
        total_players=len(rows),
        me=ranking_entry(mine, me) if mine is not None else None,
        ahead=ranking_entry(ahead, me) if ahead is not None else None,
    )
