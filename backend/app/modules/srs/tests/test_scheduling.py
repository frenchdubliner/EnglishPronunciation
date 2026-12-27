from datetime import UTC, datetime, timedelta

import pytest

from app.contracts.practice import PhonemeScore
from app.modules.srs.scheduling import (
    FAILURES_BEFORE_REST,
    INITIAL_EASE,
    MAX_EASE,
    MAX_INTERVAL_DAYS,
    MIN_EASE,
    MIN_REST,
    Schedule,
    calculate_next_review,
    new_schedule,
    review,
    score_by_phoneme,
)

NOW = datetime(2026, 3, 10, 12, tzinfo=UTC)
DAY = timedelta(days=1)


def test_a_pass_scales_the_interval() -> None:
    assert calculate_next_review(90, 0, 2.5) == (1, 2.5)
    assert calculate_next_review(90, 1, 2.5) == (2.5, 2.5)
    assert calculate_next_review(90, 10, 2.0) == (20, 2.0)


def test_ease_follows_the_score() -> None:
    eases = [calculate_next_review(s, 4, 2.5).ease_factor for s in (81, 85, 90, 95, 100)]
    assert eases == sorted(set(eases))
    assert eases[0] < 2.5 < eases[-1]


def test_a_failure_resets_the_interval_and_lowers_ease_once() -> None:
    assert calculate_next_review(69.9, 20, 2.5) == (0, 2.3)
    assert calculate_next_review(10, 0, 2.3) == (0, 2.3)


@pytest.mark.parametrize("score", [70, 75, 80])
def test_a_hold_keeps_interval_and_ease(score) -> None:
    assert calculate_next_review(score, 7, 2.2) == (7, 2.2)
    assert calculate_next_review(score, 0, 2.2) == (1, 2.2)


@pytest.mark.parametrize("score", [0, 75, 81, 100])
def test_ease_and_interval_stay_in_bounds(score) -> None:
    interval, ease = 5.0, INITIAL_EASE
    for _ in range(100):
        interval, ease = calculate_next_review(score, interval, ease)
        assert MIN_EASE <= ease <= MAX_EASE
        assert 0 <= interval <= MAX_INTERVAL_DAYS


def test_passes_when_due_space_reviews_out() -> None:
    schedule, days = new_schedule(NOW), []
    for _ in range(6):
        schedule = review(schedule, 90, schedule.next_review_date)
        days.append(schedule.interval_days)
    assert days == [1, 2.5, 6.25, 15.62, 39.05, 60]
    assert schedule.repetitions == 6


@pytest.mark.parametrize("score", [75, 100])
def test_early_success_changes_nothing(score) -> None:
    planned = Schedule(2.5, 3, 6.25, 0, NOW + DAY)
    assert review(planned, score, NOW) == planned


def test_early_failure_counts() -> None:
    planned = Schedule(2.5, 3, 6.25, 0, NOW + DAY)
    assert review(planned, 40, NOW) == Schedule(2.3, 0, 0, 1, NOW)


def test_repeated_failures_rest_until_the_next_day() -> None:
    schedule = new_schedule(NOW)
    for _ in range(FAILURES_BEFORE_REST - 1):
        schedule = review(schedule, 40, NOW)
        assert schedule.next_review_date == NOW
    schedule = review(schedule, 40, NOW)
    tomorrow = datetime(2026, 3, 11, tzinfo=UTC)
    assert schedule.next_review_date == tomorrow
    # Still failing the next day: one try, then another rest.
    assert review(schedule, 40, tomorrow).next_review_date == tomorrow + DAY
    # A success ends the run, so the next failure is immediate again.
    passed = review(schedule, 90, tomorrow)
    assert (passed.failures, passed.interval_days) == (0, 1)
    assert review(passed, 40, tomorrow).next_review_date == tomorrow


def test_rest_is_not_cut_short_by_midnight_utc() -> None:
    late = datetime(2026, 3, 10, 23, 58, tzinfo=UTC)
    schedule = Schedule(2.5, 0, 0, FAILURES_BEFORE_REST, late)
    assert review(schedule, 40, late).next_review_date == late + MIN_REST


def test_occurrences_are_averaged() -> None:
    def score(expected: str, value: float) -> PhonemeScore:
        return PhonemeScore(
            word_index=0,
            phoneme_index=0,
            expected=expected,
            heard=None,
            score=value,
            start_ms=0,
            end_ms=1,
        )

    items = [score("s", 100), score("ə", 50), score("s", 60)]
    assert score_by_phoneme(items) == {"s": 80, "ə": 50}
    assert score_by_phoneme([]) == {}
