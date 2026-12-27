from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier
from uuid import UUID

import pytest
from sqlalchemy import select

from app.contracts.gamification import XpAward
from app.contracts.practice import GradeResult
from app.core.db import new_session
from app.modules.content.models import Exercise
from app.modules.gamification.models import XpEvent
from app.modules.gamification.service import GamificationService
from app.modules.practice.models import Attempt


@pytest.fixture
def clock(monkeypatch):
    class Clock:
        now = datetime(2026, 3, 10, 12, tzinfo=UTC)

    monkeypatch.setattr("app.modules.gamification.service.utcnow", lambda: Clock.now)
    return Clock


@pytest.fixture
def new_attempt(user):
    def create() -> UUID:
        with new_session() as session, session.begin():
            exercise = Exercise(kind="word", accent="en-GB-RP", level=1, text="x", words=[])
            session.add(exercise)
            session.flush()
            attempt = Attempt(user_id=user.id, exercise_id=exercise.id)
            session.add(attempt)
            session.flush()
            return attempt.id

    return create


def award(user, attempt_id: UUID, overall: float = 95) -> XpAward:
    result = GradeResult(
        overall=overall, pronunciation=overall, prosody=None, phonemes=[], model_version="test"
    )
    with new_session() as session, session.begin():
        return GamificationService(session).award_attempt(user.id, attempt_id, result)


def progress(user):
    with new_session() as session:
        return GamificationService(session).get_progress(user.id)


def test_a_new_user_is_level_one(user, user_client) -> None:
    assert user_client.get("/api/v1/progress").json() == {
        "level": 1,
        "xp_total": 0,
        "xp_into_level": 0,
        "xp_for_next_level": 100,
        "streak_days": 0,
        "last_active_on": None,
    }
    with new_session() as session:
        assert GamificationService(session).get_level(user.id) == 1


def test_level_up_is_reported_once_and_repeatable(user, new_attempt, clock) -> None:
    attempts = [new_attempt() for _ in range(6)]
    awards = [award(user, a) for a in attempts]
    assert [a.new_level for a in awards] == [None, None, None, None, 2, None]
    before = progress(user)
    assert (before.level, before.xp_total, before.xp_into_level) == (2, 120, 20)
    assert before.xp_for_next_level == 200

    clock.now += timedelta(days=1)
    assert [award(user, a, overall=10) for a in attempts] == awards
    assert progress(user) == before


def test_bad_recordings_earn_nothing(user, new_attempt, clock) -> None:
    assert [award(user, new_attempt(), 40).xp for _ in range(5)] == [0] * 5
    assert (progress(user).xp_total, progress(user).streak_days) == (0, 1)


def test_streak_over_days(user, new_attempt, clock) -> None:
    def day(attempts: int) -> int:
        for _ in range(attempts):
            award(user, new_attempt())
        shown = progress(user).streak_days
        clock.now += timedelta(days=1)
        return shown

    assert [day(2), day(1), day(0), day(0), day(1)] == [1, 2, 2, 0, 1]


def in_parallel(user, attempts: list[UUID]) -> list[XpAward]:
    barrier = Barrier(len(attempts))

    def run(attempt_id: UUID) -> XpAward:
        barrier.wait()
        return award(user, attempt_id)

    with ThreadPoolExecutor(len(attempts)) as pool:
        return list(pool.map(run, attempts))


def test_parallel_first_attempts_lose_no_xp(user, new_attempt) -> None:
    awards = in_parallel(user, [new_attempt() for _ in range(8)])
    assert progress(user).xp_total == sum(a.xp for a in awards) == 160
    assert [a.new_level for a in awards if a.new_level] == [2]


def test_the_same_attempt_in_parallel_is_awarded_once(user, new_attempt) -> None:
    awards = in_parallel(user, [new_attempt()] * 8)
    assert awards == [XpAward(xp=20, new_level=None)] * 8
    assert progress(user).xp_total == 20


def test_activity_includes_days_without_practice(user, new_attempt, user_client, monkeypatch):
    now = datetime(2026, 3, 10, 0, 30, tzinfo=UTC)
    monkeypatch.setattr("app.modules.gamification.service.utcnow", lambda: now)
    # Two days ago, just before midnight; today; and before the period.
    for overall, ago in ((95, 24.6), (50, 0), (85, 0), (95, 72)):
        attempt_id = new_attempt()
        award(user, attempt_id, overall)
        with new_session() as session, session.begin():
            event = session.scalars(select(XpEvent).where(XpEvent.attempt_id == attempt_id)).one()
            event.created_at = now - timedelta(hours=ago)
    assert user_client.get("/api/v1/progress/activity?days=3").json() == [
        {"day": "2026-03-08", "attempts": 1, "xp": 20},
        {"day": "2026-03-09", "attempts": 0, "xp": 0},
        {"day": "2026-03-10", "attempts": 2, "xp": 15},
    ]
