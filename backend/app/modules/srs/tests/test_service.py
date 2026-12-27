from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier
from uuid import UUID

import pytest
from sqlalchemy import func, select

from app.contracts.common import Accent
from app.contracts.content import ExerciseKind, ExerciseRead, ExerciseWord
from app.contracts.practice import GradeResult, PhonemeScore
from app.core.db import new_session
from app.modules.content.models import Exercise
from app.modules.practice.models import Attempt
from app.modules.srs.models import UserPhonemeMastery, UserScoreHistory
from app.modules.srs.service import SrsService
from app.wiring import get_content, get_gamification

RP, GA = Accent.EN_GB_RP, Accent.EN_US_GA


class FakeContent:
    def __init__(self, *sounds: str) -> None:
        self.exercises = [
            ExerciseRead(
                id=UUID(int=i),
                kind=ExerciseKind.SENTENCE,
                accent=RP,
                level=1 + i // 3,  # three exercises per level
                text=text,
                words=[ExerciseWord(text=text, phonemes=text.split())],
                has_reference_audio=False,
            )
            for i, text in enumerate(sounds)
        ]

    def find_exercises(self, accent, max_level, phonemes=None):
        return [
            e
            for e in self.exercises
            if e.accent == accent
            and e.level <= max_level
            and (phonemes is None or set(phonemes) & set(e.words[0].phonemes))
        ]


class FakeLevels:
    def __init__(self, level: int = 1) -> None:
        self.level = level

    def get_level(self, user_id: UUID) -> int:
        return self.level


@pytest.fixture
def clock(monkeypatch):
    class Clock:
        now = datetime(2026, 3, 10, 12, tzinfo=UTC)

    monkeypatch.setattr("app.modules.srs.service.utcnow", lambda: Clock.now)
    return Clock


@pytest.fixture
def new_attempt(user):
    def create() -> UUID:
        with new_session() as session, session.begin():
            exercise = Exercise(kind="word", accent=RP, level=1, text="x", words=[])
            session.add(exercise)
            session.flush()
            attempt = Attempt(user_id=user.id, exercise_id=exercise.id)
            session.add(attempt)
            session.flush()
            return attempt.id

    return create


def graded(*scores: tuple[str, float]) -> GradeResult:
    return GradeResult(
        overall=50,
        pronunciation=50,
        prosody=None,
        phonemes=[
            PhonemeScore(
                word_index=0,
                phoneme_index=i,
                expected=sound,
                heard=None,
                score=score,
                start_ms=0,
                end_ms=1,
            )
            for i, (sound, score) in enumerate(scores)
        ],
        model_version="test",
    )


def record(user, attempt_id, *scores, accent=RP) -> None:
    with new_session() as session, session.begin():
        exercise_id = session.get_one(Attempt, attempt_id).exercise_id
        SrsService(session, FakeContent(), FakeLevels()).record_attempt(
            user.id, attempt_id, exercise_id, accent, graded(*scores)
        )


def queue(user, content=None, accent=RP, limit=20, level=1):
    with new_session() as session:
        service = SrsService(session, content or FakeContent(), FakeLevels(level))
        return service.get_queue(user.id, accent, limit)


def mastery() -> dict[str, UserPhonemeMastery]:
    with new_session() as session:
        return {row.phoneme: row for row in session.scalars(select(UserPhonemeMastery))}


def test_attempt_updates_each_sound_once(user, new_attempt, clock) -> None:
    record(user, new_attempt(), ("s", 100), ("θ", 30), ("s", 90), ("r", 75))
    rows = mastery()
    assert set(rows) == {"s", "θ", "r"}
    assert (rows["s"].repetitions, rows["s"].interval_days, rows["s"].last_score) == (1, 1, 95)
    assert rows["s"].next_review_date == clock.now + timedelta(days=1)
    assert (rows["θ"].failures, rows["θ"].next_review_date) == (1, clock.now)
    assert (rows["r"].repetitions, rows["r"].interval_days) == (0, 1)
    with new_session() as session:
        history = session.scalars(select(UserScoreHistory)).all()
        assert {h.phoneme: h.score for h in history} == {"s": 95, "θ": 30, "r": 75}


def test_recording_twice_changes_nothing(user, new_attempt, clock) -> None:
    attempt = new_attempt()
    record(user, attempt, ("s", 90), ("θ", 30))
    before = {p: (r.failures, r.last_score, r.next_review_date) for p, r in mastery().items()}
    clock.now += timedelta(days=5)
    record(user, attempt, ("s", 90), ("θ", 30), ("z", 10))
    assert before == {
        p: (r.failures, r.last_score, r.next_review_date) for p, r in mastery().items()
    }
    record(user, new_attempt())  # nothing graded


def test_early_practice_updates_only_the_last_score(user, new_attempt, clock) -> None:
    record(user, new_attempt(), ("s", 90))
    due = mastery()["s"].next_review_date
    clock.now += timedelta(hours=1)
    record(user, new_attempt(), ("s", 100))
    row = mastery()["s"]
    assert (row.next_review_date, row.interval_days, row.last_score) == (due, 1, 100)


def test_queue_lists_weak_sounds_first(user, new_attempt, clock) -> None:
    record(user, new_attempt(), ("r", 60), ("θ", 30), ("s", 90))
    result = queue(user, FakeContent("s", "r", "θ", "n"), level=9)
    assert [p.phoneme for p in result.due_phonemes] == ["θ", "r"]
    assert [(i.exercise.text, i.target_phonemes) for i in result.items] == [
        ("θ", ["θ"]),
        ("r", ["r"]),
        ("n", []),  # a new sound
        ("s", []),  # known, but this exercise was never practised
    ]
    assert result.next_review_date == clock.now + timedelta(days=1)

    clock.now += timedelta(days=1)  # "s" is due from exactly this moment
    result = queue(user)
    assert [p.phoneme for p in result.due_phonemes] == ["θ", "r", "s"]
    assert result.next_review_date is None


def test_queue_separates_accents_and_respects_level(user, new_attempt, clock) -> None:
    record(user, new_attempt(), ("θ", 30), accent=GA)
    content = FakeContent("a", "b", "c", "d")
    result = queue(user, content)
    assert result.due_phonemes == [] and result.next_review_date is None
    assert [i.exercise.text for i in result.items] == ["a", "b", "c"]
    assert [p.phoneme for p in queue(user, accent=GA).due_phonemes] == ["θ"]


def test_failing_sound_rests_then_returns(user, new_attempt, clock) -> None:
    content = FakeContent("ɔɪ")
    for _ in range(3):
        record(user, new_attempt(), ("ɔɪ", 20))
    resting = queue(user, content)
    assert resting.due_phonemes == [] and resting.items[0].target_phonemes == []
    clock.now += timedelta(days=1)
    assert [i.target_phonemes for i in queue(user, content).items] == [["ɔɪ"]]


def test_queue_never_runs_dry(user, new_attempt, clock) -> None:
    content = FakeContent("s", "r", "s r")
    for exercise, scores in zip(content.exercises[:2], (("s", 95), ("r", 95)), strict=True):
        with new_session() as session, session.begin():
            row = Exercise(id=exercise.id, kind="word", accent=RP, level=1, text="x", words=[])
            session.add(row)
            session.flush()
            attempt = Attempt(user_id=user.id, exercise_id=row.id)
            session.add(attempt)
            session.flush()
            attempt_id = attempt.id
        record(user, attempt_id, scores)
    result = queue(user, content)
    assert result.due_phonemes == []
    assert [i.exercise.text for i in result.items] == ["s r", "s", "r"]  # new, then oldest first


def test_queue_over_http(user_client) -> None:
    app = user_client.app
    app.dependency_overrides[get_content] = lambda: FakeContent("a", "b")
    app.dependency_overrides[get_gamification] = lambda: FakeLevels()
    response = user_client.get("/api/v1/srs/queue", params={"limit": 1})
    assert response.status_code == 200
    assert [i["exercise"]["text"] for i in response.json()["items"]] == ["a"]


SOUNDS = ["s", "θ", "r", "z", "v", "n"]


def in_parallel(user, attempts: list[UUID]) -> None:
    barrier = Barrier(len(attempts))

    def run(i: int) -> None:
        shift = i % len(SOUNDS)  # each attempt has the sounds in another order
        barrier.wait()
        record(user, attempts[i], *((s, 10) for s in SOUNDS[shift:] + SOUNDS[:shift]))

    with ThreadPoolExecutor(len(attempts)) as pool:
        list(pool.map(run, range(len(attempts))))


def test_parallel_attempts_all_count(user, new_attempt) -> None:
    in_parallel(user, [new_attempt() for _ in range(8)])
    assert {p: r.failures for p, r in mastery().items()} == dict.fromkeys(SOUNDS, 8)


def test_the_same_attempt_in_parallel_counts_once(user, new_attempt) -> None:
    in_parallel(user, [new_attempt()] * 8)
    assert {p: r.failures for p, r in mastery().items()} == dict.fromkeys(SOUNDS, 1)
    with new_session() as session:
        assert session.scalar(select(func.count()).select_from(UserScoreHistory)) == len(SOUNDS)


def test_sounds(user, new_attempt, user_client) -> None:
    def add(version: str, *scores: float) -> None:
        for score in scores:
            attempt_id = new_attempt()
            record(user, attempt_id, ("s", score))
            with new_session() as session, session.begin():
                row = session.scalars(
                    select(UserScoreHistory).where(UserScoreHistory.attempt_id == attempt_id)
                ).one()
                row.model_version = version
                row.created_at = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=next(day))

    def sounds(accent=RP):
        return user_client.get("/api/v1/srs/sounds", params={"accent": accent}).json()

    day = iter(range(100))
    assert sounds() == []
    add("1", 0, 10, 20, 30, 40, 50, 60, 70, 80)
    record(user, new_attempt(), ("θ", 30))
    assert [(s["phoneme"], s["recent_score"], s["attempts"]) for s in sounds()] == [
        ("θ", 30, 1),
        ("s", 60, 9),
    ]
    assert sounds()[1]["previous_score"] is None, "only four recordings before the last five"
    add("1", 90)
    assert (sounds()[1]["recent_score"], sounds()[1]["previous_score"]) == (70, 20)
    add("2", 100)
    s = sounds()[1]
    assert (s["recent_score"], s["previous_score"], s["attempts"]) == (100, None, 11), "a new scale"
    assert sounds(GA) == []
