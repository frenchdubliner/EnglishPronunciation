import time
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.contracts.common import Accent
from app.contracts.ports import GradingError
from app.contracts.practice import GradeResult, PhonemeScore
from app.core.config import get_settings
from app.core.db import new_session
from app.main import create_app
from app.modules.auth.models import User
from app.modules.content.models import Exercise
from app.modules.practice import worker
from app.modules.practice.models import Attempt
from app.wiring import get_current_user, get_gamification

URL = "/api/v1/attempts"
RP = Accent.EN_GB_RP


class FakeGrading:
    """Scores 95, unless `error` is set."""

    def __init__(self) -> None:
        self.error: Exception | None = None
        self.recordings: list[bytes] = []

    def prepare(self) -> None: ...

    def grade(self, recording, target) -> GradeResult:
        self.recordings.append(recording.read_bytes())
        if self.error:
            raise self.error
        return GradeResult(
            overall=95,
            pronunciation=95,
            prosody=None,
            phonemes=[
                PhonemeScore(
                    word_index=0,
                    phoneme_index=i,
                    expected=symbol,
                    heard=symbol,
                    score=95,
                    start_ms=0,
                    end_ms=10,
                )
                for i, symbol in enumerate(target.words[0].phonemes)
            ],
            model_version="fake",
        )


@pytest.fixture(autouse=True)
def grading(monkeypatch) -> FakeGrading:
    fake = FakeGrading()
    monkeypatch.setattr(worker, "get_grading", lambda: fake)
    return fake


@pytest.fixture
def exercise_id() -> UUID:
    with new_session() as session, session.begin():
        words = [{"text": "go", "phonemes": ["ɡ", "əʊ"]}]
        row = Exercise(kind="sentence", accent=RP, level=1, text="go", words=words)
        session.add(row)
        session.flush()
        return row.id


def submit(client, exercise_id, wav: bytes = b"RIFF"):
    files = {"audio": ("a.wav", wav, "audio/wav")}
    return client.post(URL, data={"exercise_id": str(exercise_id)}, files=files)


def finished(client, exercise_id) -> dict:
    response = submit(client, exercise_id)
    assert (response.status_code, response.json()["status"]) == (202, "pending")
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        attempt = client.get(f"{URL}/{response.json()['id']}").json()
        if attempt["status"] != "pending":
            return attempt
        time.sleep(0.01)
    raise AssertionError("still pending")


def recordings() -> list:
    return list((get_settings().media_dir / "recordings").glob("*"))


def pending_attempt(user, exercise_id) -> UUID:
    with new_session() as session, session.begin():
        row = Attempt(user_id=user.id, exercise_id=exercise_id, recording_path="recordings/x.wav")
        session.add(row)
        session.flush()
        return row.id


def test_attempt_is_graded_and_rewarded(user_client, exercise_id, grading) -> None:
    attempt = finished(user_client, exercise_id)
    assert (attempt["status"], attempt["xp_awarded"], attempt["error_code"]) == ("graded", 20, None)
    assert [p["expected"] for p in attempt["result"]["phonemes"]] == ["ɡ", "əʊ"]
    assert grading.recordings == [b"RIFF"]
    assert recordings() == [], "recordings are personal data"

    progress = user_client.get("/api/v1/progress").json()
    assert (progress["xp_total"], progress["streak_days"]) == (20, 1)
    assert user_client.get("/api/v1/srs/queue").json()["next_review_date"] is not None


def test_recordings_can_be_kept(user_client, exercise_id, monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "keep_recordings", True)
    finished(user_client, exercise_id)
    assert [p.read_bytes() for p in recordings()] == [b"RIFF"]


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (GradingError("no_speech", "silent"), "no_speech"),
        (ValueError("unknown phoneme"), "internal_error"),
        (ImportError("torch"), "grading_unavailable"),
    ],
)
def test_failed_grading(user_client, exercise_id, grading, error, code) -> None:
    grading.error = error
    attempt = finished(user_client, exercise_id)
    assert (attempt["status"], attempt["error_code"]) == ("failed", code)
    assert attempt["result"] is attempt["xp_awarded"] is None
    assert recordings() == []
    assert user_client.get("/api/v1/progress").json()["xp_total"] == 0

    grading.error = None
    assert finished(user_client, exercise_id)["status"] == "graded", "the worker keeps running"


def test_nothing_is_saved_if_the_reward_fails(user_client, exercise_id, monkeypatch) -> None:
    def broken(session):
        class Broken:
            def award_attempt(self, *_):
                raise RuntimeError("boom")

        return Broken()

    monkeypatch.setattr(worker, "get_gamification", broken)
    attempt = finished(user_client, exercise_id)
    assert (attempt["status"], attempt["error_code"]) == ("failed", "internal_error")
    queue = user_client.get("/api/v1/srs/queue").json()
    assert queue["next_review_date"] is None, "the reviews were rolled back too"


def test_grading_twice_rewards_once(user_client, user, exercise_id) -> None:
    attempt_id = UUID(finished(user_client, exercise_id)["id"])
    worker.grade_attempt(attempt_id)
    worker.grade_attempt(uuid4())  # deleted meanwhile
    with new_session() as session:
        assert get_gamification(session).get_progress(user.id).xp_total == 20


def test_attempts_interrupted_by_a_restart_fail(user, exercise_id) -> None:
    attempt_id = pending_attempt(user, exercise_id)
    app = create_app()
    app.dependency_overrides[get_current_user] = lambda: user
    with TestClient(app) as client:
        attempt = client.get(f"{URL}/{attempt_id}").json()
    assert (attempt["status"], attempt["error_code"]) == ("failed", "internal_error")


def test_unknown_exercise(user_client) -> None:
    assert submit(user_client, uuid4()).status_code == 404
    assert recordings() == []


def test_history_is_private_and_newest_first(user_client, user, exercise_id) -> None:
    ids = [finished(user_client, exercise_id)["id"] for _ in range(3)]
    page = user_client.get(URL, params={"limit": 2}).json()
    assert ([a["id"] for a in page["items"]], page["total"]) == (ids[:0:-1], 3)
    assert user_client.get(URL, params={"exercise_id": str(uuid4())}).json()["total"] == 0

    with new_session() as session, session.begin():
        other = User(email="other@example.com", password_hash="x", target_accent=RP)
        session.add(other)
        session.flush()
        stranger = user.model_copy(update={"id": other.id})
    user_client.app.dependency_overrides[get_current_user] = lambda: stranger
    assert user_client.get(URL).json()["total"] == 0
    assert user_client.get(f"{URL}/{ids[0]}").status_code == 404


def test_reset_deletes_all_progress_of_this_user_only(
    user_client, user, exercise_id, monkeypatch
) -> None:
    monkeypatch.setattr(get_settings(), "keep_recordings", True)

    def state() -> tuple:
        progress = user_client.get("/api/v1/progress").json()
        activity = user_client.get("/api/v1/progress/activity").json()
        return (
            user_client.get(URL).json()["total"],
            len(user_client.get("/api/v1/srs/sounds").json()),
            progress["xp_total"],
            progress["streak_days"],
            progress["last_active_on"] is None,
            sum(day["attempts"] for day in activity),
        )

    with new_session() as session, session.begin():
        row = User(email="other@example.com", password_hash="x", target_accent=RP)
        session.add(row)
        session.flush()
        other = user.model_copy(update={"id": row.id})

    practised = (1, 2, 20, 1, False, 1)
    for learner in (other, user):
        user_client.app.dependency_overrides[get_current_user] = lambda who=learner: who
        finished(user_client, exercise_id)
        assert state() == practised

    assert user_client.delete(URL).status_code == 204
    assert state() == (0, 0, 0, 0, True, 0)
    assert len(recordings()) == 1
    assert user_client.delete(URL).status_code == 204, "nothing left to delete"

    finished(user_client, exercise_id)
    assert state() == practised, "practising again starts from zero"

    user_client.app.dependency_overrides[get_current_user] = lambda: other
    assert state() == practised


def test_reset_while_an_attempt_is_being_graded(
    user_client, user, exercise_id, grading, monkeypatch
) -> None:
    attempt_id = pending_attempt(user, exercise_id)
    path = get_settings().media_dir / "recordings" / "x.wav"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"RIFF")
    grade = grading.grade

    def reset_meanwhile(recording, target) -> GradeResult:
        result = grade(recording, target)
        assert user_client.delete(URL).status_code == 204
        return result

    monkeypatch.setattr(grading, "grade", reset_meanwhile)
    worker.grade_attempt(attempt_id)
    assert user_client.get("/api/v1/progress").json()["xp_total"] == 0
    assert user_client.get("/api/v1/srs/sounds").json() == []
    assert recordings() == []
