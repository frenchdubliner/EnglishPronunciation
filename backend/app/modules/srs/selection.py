"""Which exercises to practise. Pure functions, no database."""

from collections.abc import Collection, Mapping, Sequence

from app.contracts.content import ExerciseRead
from app.contracts.srs import PracticeItem

# Added to every due sound's weight, so a nearly good sound still counts for something.
BASE_WEIGHT = 10.0


def select_exercises(
    exercises: Sequence[ExerciseRead],
    due: Mapping[str, float],
    known: Collection[str],
    limit: int,
) -> list[PracticeItem]:
    """Exercises that cover the due sounds, then ones that introduce sounds not in `known`.

    `exercises` is in learning order, which also breaks ties. `due` maps sounds to their last
    score, weakest first.
    """
    sounds = {e.id: {p for word in e.words for p in word.phonemes} for e in exercises}
    items: list[PracticeItem] = []
    used = set()

    # Each step takes the weakest uncovered sound, and of the exercises containing it, the one
    # that covers the most other weakness. Every due sound with an exercise gets one.
    uncovered = dict(due)
    for target in due:
        if len(items) >= limit:
            break
        if target not in uncovered:
            continue
        candidates = [e for e in exercises if target in sounds[e.id] and e.id not in used]
        if not candidates:
            continue
        best = max(  # the first one, if several are equal
            candidates,
            key=lambda e: sum(
                BASE_WEIGHT + 100 - score for p, score in uncovered.items() if p in sounds[e.id]
            ),
        )
        used.add(best.id)
        items.append(
            PracticeItem(exercise=best, target_phonemes=[p for p in due if p in sounds[best.id]])
        )
        uncovered = {p: s for p, s in uncovered.items() if p not in sounds[best.id]}

    for exercise in exercises:
        if len(items) >= limit:
            break
        if exercise.id not in used and not sounds[exercise.id] <= set(known):
            used.add(exercise.id)
            items.append(PracticeItem(exercise=exercise, target_phonemes=[]))
    return items
