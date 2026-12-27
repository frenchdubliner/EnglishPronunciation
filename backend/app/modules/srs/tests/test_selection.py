from datetime import UTC, datetime
from uuid import uuid4

from app.contracts.common import Accent
from app.contracts.content import ExerciseKind, ExerciseRead, ExerciseWord
from app.modules.srs.selection import select_exercises


def exercise(sounds: str) -> ExerciseRead:
    return ExerciseRead(
        id=uuid4(),
        kind=ExerciseKind.SENTENCE,
        accent=Accent.EN_GB_RP,
        level=1,
        text=sounds,
        words=[ExerciseWord(text=sounds, phonemes=sounds.split())],
        has_reference_audio=False,
    )


def chosen(exercises, due, known="", limit=10, last=None) -> list[tuple[str, list[str]]]:
    """Without the exercises that are only extra practice, unless `last` is given."""
    items = select_exercises(exercises, due, known.split(), last or {}, limit)
    if last is None:
        new = {e.id for e in exercises if not set(e.text.split()) <= set(known.split())}
        items = [i for i in items if i.target_phonemes or i.exercise.id in new]
    return [(i.exercise.text, i.target_phonemes) for i in items]


def test_few_sentences_cover_the_due_sounds() -> None:
    pool = [exercise(s) for s in ("θ", "r", "θ r", "v", "θ r v", "s")]
    assert chosen(pool, {"θ": 10, "r": 20, "v": 60}, "θ r v s") == [("θ r v", ["θ", "r", "v"])]


def test_the_weakest_sound_comes_first() -> None:
    pool = [exercise(s) for s in ("r v z", "θ")]
    due = {"θ": 10, "r": 50, "v": 50, "z": 50}
    assert [text for text, _ in chosen(pool, due, "θ r v z")] == ["θ", "r v z"]
    assert [text for text, _ in chosen(pool, due, "θ r v z", limit=1)] == ["θ"]


def test_ties_follow_learning_order_and_repeat_exactly() -> None:
    pool = [exercise(s) for s in ("a θ", "b θ")]
    results = [chosen(pool, {"θ": 10}, "a b θ") for _ in range(5)]
    assert results == [[("a θ", ["θ"])]] * 5


def test_a_sound_without_exercise_is_skipped() -> None:
    pool = [exercise("r")]
    assert chosen(pool, {"θ": 10, "r": 20}, "θ r") == [("r", ["r"])]
    assert chosen([], {"θ": 10}) == []


def test_new_sounds_follow_due_ones_without_repeats() -> None:
    pool = [exercise(s) for s in ("s", "r z", "n", "m")]
    assert chosen(pool, {"r": 20}, "r s") == [("r z", ["r"]), ("n", []), ("m", [])]


def test_a_new_user_starts_in_learning_order() -> None:
    pool = [exercise(s) for s in ("s", "s s", "r")]
    assert chosen(pool, {}, limit=2) == [("s", []), ("s s", [])]


def test_extra_practice_prefers_what_was_not_practised_lately() -> None:
    pool = [exercise(s) for s in ("a", "b", "a b", "z")]
    last = {
        pool[0].id: datetime(2026, 1, 2, tzinfo=UTC),
        pool[1].id: datetime(2026, 1, 1, tzinfo=UTC),
    }
    names = [text for text, _ in chosen(pool, {}, "a b", last=last)]
    assert names == ["z", "a b", "b", "a"]
