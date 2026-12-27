"""When to review a sound: SM-2, modified for pronunciation. Pure functions, no database.

Differences from SM-2 on flashcards:
- The grade is a measured score, so ease changes continuously instead of in five steps.
- The second interval is 1 x ease (about 2.5 days), not 6 days: a new articulation is a motor
  habit and needs closer repetition at first.
- There is a middle band that neither grows nor resets the interval, because scores are noisy.
- Sounds also occur in sentences chosen for other sounds, so reviews happen before they are due.
"""

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import UTC, datetime, time, timedelta
from statistics import fmean
from typing import NamedTuple

from app.contracts.practice import PhonemeScore

PASS_ABOVE = 80.0  # a higher score passes
FAIL_BELOW = 70.0  # a lower score fails; from here to PASS_ABOVE inclusive is a hold

INITIAL_EASE = 2.5
MIN_EASE, MAX_EASE = 1.3, 3.0
LAPSE_EASE_PENALTY = 0.2

FIRST_INTERVAL_DAYS = 1.0
MAX_INTERVAL_DAYS = 60.0

# From this many failures in a row, each further one also waits for the next day.
FAILURES_BEFORE_REST = 3
# "Next day" is the next UTC date, but midnight UTC may be minutes away.
MIN_REST = timedelta(hours=8)


class NextReview(NamedTuple):
    interval_days: float  # 0 means at once
    ease_factor: float


@dataclass(frozen=True, slots=True)
class Schedule:
    ease_factor: float
    repetitions: int
    interval_days: float
    failures: int
    next_review_date: datetime


def new_schedule(now: datetime) -> Schedule:
    return Schedule(INITIAL_EASE, 0, 0.0, 0, now)


def calculate_next_review(
    current_score: float, previous_interval: float, ease_factor: float
) -> NextReview:
    if current_score < FAIL_BELOW:
        # Interval 0 means the sound is new or already being relearned. Failing again then
        # says nothing new, and charging each retry would sink ease within minutes.
        penalty = LAPSE_EASE_PENALTY if previous_interval > 0 else 0.0
        return NextReview(0.0, _clamp_ease(ease_factor - penalty))

    if current_score <= PASS_ABOVE:
        interval = max(FIRST_INTERVAL_DAYS, previous_interval)
        return NextReview(min(MAX_INTERVAL_DAYS, interval), _clamp_ease(ease_factor))

    if previous_interval < FIRST_INTERVAL_DAYS:
        interval = FIRST_INTERVAL_DAYS
    else:
        interval = round(previous_interval * _clamp_ease(ease_factor), 2)
    # SM-2's own formula, with 80 to 100 mapped onto its passing grades 3 to 5.
    missing = 5 - (3 + (current_score - PASS_ABOVE) / 10)
    change = 0.1 - missing * (0.08 + missing * 0.02)
    return NextReview(min(MAX_INTERVAL_DAYS, interval), _clamp_ease(ease_factor + change))


def review(schedule: Schedule, score: float, now: datetime) -> Schedule:
    """The schedule after scoring a sound, whether or not it was due."""
    failed = score < FAIL_BELOW
    if not failed and now < schedule.next_review_date:
        # Saying it well again soon proves little, so the planned review stands.
        return replace(schedule, failures=0)

    interval, ease = calculate_next_review(score, schedule.interval_days, schedule.ease_factor)
    if failed:
        failures = schedule.failures + 1
        due = _next_day(now) if failures >= FAILURES_BEFORE_REST else now
        return Schedule(ease, 0, interval, failures, due)

    repetitions = schedule.repetitions + (score > PASS_ABOVE)
    return Schedule(ease, repetitions, interval, 0, now + timedelta(days=interval))


def score_by_phoneme(phonemes: Iterable[PhonemeScore]) -> dict[str, float]:
    """One score per distinct sound: the mean of its occurrences.

    The worst occurrence would fail common sounds such as ə in every long sentence, through one
    slip or one bad alignment. The best would hide a sound that is right only some of the time.
    """
    scores: dict[str, list[float]] = {}
    for item in phonemes:
        scores.setdefault(item.expected, []).append(item.score)
    return {phoneme: round(fmean(values), 1) for phoneme, values in sorted(scores.items())}


def _next_day(now: datetime) -> datetime:
    now = now.astimezone(UTC)
    midnight = datetime.combine(now.date() + timedelta(days=1), time(), UTC)
    return max(midnight, now + MIN_REST)


def _clamp_ease(ease: float) -> float:
    return round(min(MAX_EASE, max(MIN_EASE, ease)), 4)
