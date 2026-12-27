from datetime import date

import pytest

from app.modules.gamification.rules import (
    current_streak,
    extend_streak,
    level_for_xp,
    level_up,
    xp_for_score,
    xp_to_complete,
    xp_to_reach,
)

MON, TUE, WED = date(2026, 3, 9), date(2026, 3, 10), date(2026, 3, 11)


@pytest.mark.parametrize(
    ("score", "xp"),
    [(0, 0), (59.9, 0), (60, 5), (70, 10), (79.9, 10), (80, 15), (90, 20), (100, 20)],
)
def test_xp_grows_with_the_score(score, xp) -> None:
    assert xp_for_score(score) == xp


def test_level_thresholds() -> None:
    assert [xp_to_reach(level) for level in range(1, 6)] == [0, 100, 300, 600, 1000]
    for xp in range(20_000):
        level = level_for_xp(xp)
        assert xp_to_reach(level) <= xp < xp_to_reach(level + 1)
    assert all(xp_to_complete(n) == xp_to_reach(n + 1) - xp_to_reach(n) for n in range(1, 50))


def test_level_up_only_when_crossing() -> None:
    assert level_up(85, 99) is None
    assert level_up(85, 100) == 2
    assert level_up(100, 120) is None
    assert level_up(0, 700) == 4


def test_streak() -> None:
    assert extend_streak(0, None, MON) == 1
    assert extend_streak(4, MON, MON) == 4
    assert extend_streak(4, MON, TUE) == 5
    assert extend_streak(4, MON, WED) == 1

    assert current_streak(0, None, MON) == 0
    assert current_streak(4, MON, MON) == 4
    assert current_streak(4, MON, TUE) == 4
    assert current_streak(4, MON, WED) == 0
