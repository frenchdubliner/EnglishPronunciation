import json
from uuid import uuid4

import pytest

from app.contracts.common import Accent
from app.core.db import new_session
from app.core.errors import NotFoundError
from app.modules.content import seed as seeding
from app.modules.content import service as service_module
from app.modules.content.models import Exercise
from app.modules.content.service import ContentService

API = "/api/v1"
RP, GA = Accent.EN_GB_RP, Accent.EN_US_GA


@pytest.fixture
def small(tmp_path, monkeypatch):
    """Seeds a small file instead of the real one; call with (accent, level, text, sounds)."""

    def load(*rows) -> None:
        content = {
            "phonemes": [{"accent": RP, "symbol": "θ", "example_word": "think"}],
            "exercises": [
                {
                    "accent": accent,
                    "kind": "word",
                    "level": level,
                    "text": text,
                    "words": [{"text": text, "phonemes": sounds.split()}],
                }
                for accent, level, text, sounds in rows
            ],
        }
        path = tmp_path / "exercises.json"
        path.write_text(json.dumps(content), encoding="utf-8")
        monkeypatch.setattr(seeding, "DATA", path)
        with new_session() as session, session.begin():
            seeding.seed(session)

    return load


def find(*args) -> list[str]:
    with new_session() as session:
        return [e.text for e in ContentService(session).find_exercises(*args)]


def test_find_exercises(small) -> None:
    small((RP, 2, "c", "θ s"), (RP, 1, "b", "s"), (RP, 1, "a", "θ"), (GA, 1, "g", "θ"))
    assert find(RP, 1) == ["b", "a"]
    assert find(RP, 2) == ["b", "a", "c"]
    assert find(RP, 2, ["θ", "z"]) == ["a", "c"]
    assert find(RP, 2, []) == []


def test_seeding_again_updates_in_place(small) -> None:
    small((RP, 1, "a", "x"), (RP, 1, "b", "y"))
    id_ = seeding.exercise_id(RP, "word", "b")
    with new_session() as session, session.begin():
        session.get_one(Exercise, id_).reference_audio_path = "old.wav"

    small((RP, 1, "b", "z"), (RP, 1, "c", "y"))
    assert find(RP, 9) == ["b", "c"], "a is no longer offered"
    with new_session() as session:
        service = ContentService(session)
        assert service.get_exercise(id_).words[0].phonemes == ["z"]
        assert not service.get_exercise(id_).has_reference_audio, "the file has no recording"
        removed = seeding.exercise_id(RP, "word", "a")
        assert service.get_exercise(removed).text == "a", "past attempts still refer to it"

    small((RP, 1, "a", "x"))
    assert find(RP, 9) == ["a"]


def test_reference_audio(small, user_client, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(service_module, "AUDIO", tmp_path)
    small((RP, 1, "a", "x"))
    id_ = seeding.exercise_id(RP, "word", "a")
    url = f"{API}/exercises/{id_}/reference-audio"
    assert user_client.get(url).status_code == 404

    with new_session() as session, session.begin():
        session.get_one(Exercise, id_).reference_audio_path = "a.wav"
    assert user_client.get(url).status_code == 404, "the file is missing"

    (tmp_path / "a.wav").write_bytes(b"RIFF")
    response = user_client.get(url)
    assert (response.content, response.headers["content-type"]) == (b"RIFF", "audio/wav")
    part = user_client.get(url, headers={"Range": "bytes=1-2"})
    assert (part.status_code, part.content) == (206, b"IF"), "players need this to seek"
    with new_session() as session:
        assert ContentService(session).get_grading_target(id_).reference_audio == tmp_path / "a.wav"


def test_unknown_exercise(user_client) -> None:
    assert user_client.get(f"{API}/exercises/{uuid4()}").json()["code"] == "not_found"
    with new_session() as session, pytest.raises(NotFoundError):
        ContentService(session).get_grading_target(uuid4())


def test_api_with_the_real_content(user_client) -> None:
    with new_session() as session, session.begin():
        count = seeding.seed(session)
    totals = 0
    for accent in (RP, GA):
        page = user_client.get(f"{API}/exercises", params={"accent": accent, "limit": 5}).json()
        assert len(page["items"]) == 5
        totals += page["total"]
    assert totals == count

    params = {"accent": GA, "kind": "sentence", "level": 2, "limit": 3, "offset": 2}
    page = user_client.get(f"{API}/exercises", params=params).json()
    assert {(e["kind"], e["level"], e["accent"]) for e in page["items"]} == {("sentence", 2, GA)}
    one = page["items"][0]
    assert user_client.get(f"{API}/exercises/{one['id']}").json() == one

    phonemes = user_client.get(f"{API}/phonemes", params={"accent": RP}).json()
    assert {"ɒ", "əʊ", "θ"} <= {p["symbol"] for p in phonemes}
    queue = user_client.get(f"{API}/srs/queue").json()
    assert len(queue["items"]) == 20, "a new learner can start"
