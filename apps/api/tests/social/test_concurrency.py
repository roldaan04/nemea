"""Carreras reales con commits (ADR 0008): solicitudes cruzadas, cupo de miembros y de grupos."""

import threading
import uuid
from collections.abc import Callable
from dataclasses import replace
from functools import partial

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

import app.modules.social.groups as groups_module
from app.modules.notifications.models import ActivityEvent
from app.modules.social import friends, group_invites, groups
from app.modules.social.errors import GroupFullError, GroupLimitReachedError
from app.modules.social.models import Friendship, Group, GroupMember
from app.modules.social.policy import CURRENT_SOCIAL
from app.modules.social.schemas import GroupInvitesResult
from tests.participations.support import WEDNESDAY, add_profile


def _users(sessions: sessionmaker[Session], count: int) -> list[uuid.UUID]:
    with sessions() as session:
        ids = [add_profile(session) for _ in range(count)]
        session.commit()
    return ids


def _race(sessions: sessionmaker[Session], jobs: list[Callable[[Session], object]]) -> list[object]:
    barrier = threading.Barrier(len(jobs))
    results: list[object] = [None] * len(jobs)

    def worker(index: int) -> None:
        with sessions() as session:
            barrier.wait()
            try:
                results[index] = jobs[index](session)
            except Exception as exc:
                results[index] = exc

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(len(jobs))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    return results


def _username(user_id: uuid.UUID) -> str:
    return f"u{user_id.hex[:12]}"  # el que pone `add_profile`


def _join(session: Session, *, user_id: uuid.UUID, code: str) -> object:
    return groups.join_group(session, user_id, code, now=WEDNESDAY)


def _create(session: Session, *, owner: uuid.UUID, name: str) -> object:
    return groups.create_group(session, owner, name, now=WEDNESDAY)


def test_crossed_requests_at_once_end_in_one_accepted_friendship(
    committed_sessions: sessionmaker[Session],
) -> None:
    ana, bea = _users(committed_sessions, 2)

    results = _race(
        committed_sessions,
        [
            lambda s: friends.send_request(s, ana, _username(bea), now=WEDNESDAY),
            lambda s: friends.send_request(s, bea, _username(ana), now=WEDNESDAY),
        ],
    )

    assert sorted(r.status for r in results) == ["accepted", "pending"]  # type: ignore[attr-defined]
    with committed_sessions() as session:
        rows = list(session.scalars(select(Friendship)))
    assert [row.status for row in rows] == ["accepted"]


def test_simultaneous_joins_never_exceed_the_member_limit(
    committed_sessions: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        groups_module, "CURRENT_SOCIAL", replace(CURRENT_SOCIAL, max_group_members=3)
    )
    owner, *joiners = _users(committed_sessions, 5)
    with committed_sessions() as session:
        code = groups.create_group(session, owner, "Carrera", now=WEDNESDAY).invite_code

    results = _race(
        committed_sessions,
        [partial(_join, user_id=u, code=code) for u in joiners],
    )

    assert sum(isinstance(r, GroupFullError) for r in results) == 2
    with committed_sessions() as session:
        assert session.scalar(select(func.count()).select_from(GroupMember)) == 3


def test_simultaneous_creations_respect_the_owned_limit(
    committed_sessions: sessionmaker[Session],
) -> None:
    (owner,) = _users(committed_sessions, 1)
    extra = 2
    results = _race(
        committed_sessions,
        [
            partial(_create, owner=owner, name=f"Grupo {i}")
            for i in range(CURRENT_SOCIAL.max_owned_groups + extra)
        ],
    )

    assert sum(isinstance(r, GroupLimitReachedError) for r in results) == extra
    with committed_sessions() as session:
        assert (
            session.scalar(select(func.count()).select_from(Group))
            == CURRENT_SOCIAL.max_owned_groups
        )


def test_simultaneous_invites_notify_each_friend_once(
    committed_sessions: sessionmaker[Session],
) -> None:
    owner, friend = _users(committed_sessions, 2)
    with committed_sessions() as session:
        friends.send_request(session, owner, _username(friend), now=WEDNESDAY)
        friends.accept_request(session, friend, owner, now=WEDNESDAY)
        group_id = groups.create_group(session, owner, "Carrera", now=WEDNESDAY).id

    invite = partial(
        group_invites.invite_friends, me=owner, group_id=group_id, user_ids=[friend], now=WEDNESDAY
    )
    results = _race(committed_sessions, [invite, invite])

    assert sorted(len(r.invited) for r in results if isinstance(r, GroupInvitesResult)) == [0, 1]
    with committed_sessions() as session:
        notices = session.scalar(
            select(func.count())
            .select_from(ActivityEvent)
            .where(ActivityEvent.user_id == friend, ActivityEvent.kind == "group_invite")
        )
    assert notices == 1
