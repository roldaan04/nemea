"""Códigos de invitación únicos entre amigos y grupos (comparten espacio: un código, un destino).

La colisión entre dos generaciones simultáneas del mismo código es despreciable (31^8 ≈ 8,5·10^11)
y, si ocurriera, la restricción única de la BD la detiene (500 y el usuario reintenta).
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.social.models import FriendInvite, Group
from app.modules.social.policy import new_invite_code

_ATTEMPTS = 5


def free_invite_code(session: Session) -> str:
    for _ in range(_ATTEMPTS):
        code = new_invite_code()
        in_friends = session.scalar(select(FriendInvite.user_id).where(FriendInvite.code == code))
        in_groups = session.scalar(select(Group.id).where(Group.invite_code == code))
        if in_friends is None and in_groups is None:
            return code
    raise RuntimeError("invite_code_space_exhausted")
