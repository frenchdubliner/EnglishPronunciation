"""Checks the generated exercises against the grader, which the content module cannot import."""

import json
import tomllib
import wave
from collections import Counter

from app.modules.content.seed import DATA, exercise_id
from app.modules.content.service import AUDIO
from app.modules.grading.phonemes import ACCEPTED

CONTENT = json.loads(DATA.read_text("utf-8"))
EXERCISES = CONTENT["exercises"]


def test_every_phoneme_can_be_graded() -> None:
    for exercise in EXERCISES:
        used = {p for word in exercise["words"] for p in word["phonemes"]}
        assert used and used <= set(ACCEPTED[exercise["accent"]]), exercise["text"]


def test_generated_file_matches_the_source() -> None:
    source = tomllib.loads((DATA.parent / "source.toml").read_text("utf-8"))
    expected = {
        (text, entry["level"])
        for section in ("sentence", "drill")
        for entry in source[section]
        for text in [entry["text"]]
    }
    assert {(e["text"], e["level"]) for e in EXERCISES} == expected, "run `make content`"


def test_exercises_and_sounds_are_unique() -> None:
    ids = Counter(exercise_id(e["accent"], e["kind"], e["text"]) for e in EXERCISES)
    assert [i for i, n in ids.items() if n > 1] == []
    sounds = Counter((p["accent"], p["symbol"]) for p in CONTENT["phonemes"])
    assert [s for s, n in sounds.items() if n > 1] == []


def test_words_appear_in_the_text_in_order() -> None:
    for exercise in EXERCISES:
        position = 0
        for word in exercise["words"]:
            position = exercise["text"].index(word["text"], position) + len(word["text"])


def test_recordings_match_the_exercises() -> None:
    recorded = [e for e in EXERCISES if "reference_audio_path" in e]
    names = [e["reference_audio_path"] for e in recorded]
    assert sorted(names) == sorted(path.name for path in AUDIO.glob("*.wav"))
    assert {e["text"] for e in EXERCISES if e["kind"] == "sentence"} <= {
        e["text"] for e in recorded
    }, "every sentence can be listened to"
    for exercise in recorded:
        with wave.open(str(AUDIO / exercise["reference_audio_path"])) as wav:
            assert (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) == (16000, 1, 2)
            duration = 1000 * wav.getnframes() / 16000
        spans = [word["reference_span"] for word in exercise["words"]]
        times = [t for span in spans for t in (span["start_ms"], span["end_ms"])]
        assert times == sorted(times) and times[-1] <= duration + 20, exercise["text"]
