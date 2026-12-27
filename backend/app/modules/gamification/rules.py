"""XP, levels and streaks. Pure functions, no database."""

from datetime import date, timedelta
from math import isqrt

BASE_XP = 10
# (minimum overall score, multiplier), best first. Below the last one an attempt earns
# nothing, so repeating bad recordings is worthless.
MULTIPLIERS = ((90.0, 2.0), (80.0, 1.5), (70.0, 1.0), (60.0, 0.5))

# Level n takes LEVEL_STEP x n XP to complete: level 2 at 100 XP in total, then 300, 600, 1000...
LEVEL_STEP = 100


def xp_for_score(overall: float) -> int:
    for minimum, multiplier in MULTIPLIERS:
        if overall >= minimum:
            return round(BASE_XP * multiplier)
    return 0


def xp_to_reach(level: int) -> int:
    """Total XP at which a level starts."""
    return LEVEL_STEP * level * (level - 1) // 2


def xp_to_complete(level: int) -> int:
    return LEVEL_STEP * level


def level_for_xp(xp_total: int) -> int:
    """The largest level whose xp_to_reach is not above xp_total."""
    return (1 + isqrt(1 + 4 * (2 * xp_total // LEVEL_STEP))) // 2


def level_up(xp_before: int, xp_after: int) -> int | None:
    """The level reached by going from one total to the other, if it is a new one."""
    level = level_for_xp(xp_after)
    return level if level > level_for_xp(xp_before) else None


def extend_streak(streak_days: int, last_active_on: date | None, today: date) -> int:
    """The streak after practising today."""
    if last_active_on is None or last_active_on < today - timedelta(days=1):
        return 1
    if last_active_on == today - timedelta(days=1):
        return streak_days + 1
    return streak_days  # already counted today


def current_streak(streak_days: int, last_active_on: date | None, today: date) -> int:
    """The streak to show: it survives until a whole day has been missed."""
    if last_active_on is None or last_active_on < today - timedelta(days=1):
        return 0
    return streak_days
