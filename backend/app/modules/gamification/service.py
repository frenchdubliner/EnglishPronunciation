from datetime import UTC, datetime, time, timedelta
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import Session

from app.contracts.gamification import DayActivity, ProgressRead, XpAward
from app.contracts.practice import GradeResult
from app.core.db import utcnow
from app.modules.gamification.models import UserProgress, XpEvent
from app.modules.gamification.rules import (
    current_streak,
    extend_streak,
    level_for_xp,
    level_up,
    xp_for_score,
    xp_to_complete,
    xp_to_reach,
)


class GamificationService:
    """Implements GamificationPort."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_progress(self, user_id: UUID) -> ProgressRead:
        """Return level 1 with zero XP for a user who has not practised yet."""
        row = self._session.get(UserProgress, user_id)
        xp_total = row.xp_total if row else 0
        last_active_on = row.last_active_on if row else None
        level = level_for_xp(xp_total)
        return ProgressRead(
            level=level,
            xp_total=xp_total,
            xp_into_level=xp_total - xp_to_reach(level),
            xp_for_next_level=xp_to_complete(level),
            streak_days=current_streak(
                row.streak_days if row else 0, last_active_on, utcnow().date()
            ),
            last_active_on=last_active_on,
        )

    def get_activity(self, user_id: UUID, days: int) -> list[DayActivity]:
        """The last `days` days up to today, oldest first, including those without practice."""
        today = utcnow().date()
        first = today - timedelta(days=days - 1)
        activity = {
            day: DayActivity(day=day, attempts=0, xp=0)
            for day in (first + timedelta(days=n) for n in range(days))
        }
        # Added up here, because databases disagree on how to turn a time into a UTC date.
        rows = self._session.execute(
            select(XpEvent.created_at, XpEvent.amount).where(
                XpEvent.user_id == user_id,
                XpEvent.created_at >= datetime.combine(first, time(), UTC),
            )
        )
        for created_at, amount in rows:
            if day := activity.get(created_at.astimezone(UTC).date()):
                day.attempts += 1
                day.xp += amount
        return list(activity.values())

    def get_level(self, user_id: UUID) -> int:
        row = self._session.get(UserProgress, user_id)
        return level_for_xp(row.xp_total if row else 0)

    def award_attempt(self, user_id: UUID, attempt_id: UUID, result: GradeResult) -> XpAward:
        progress = self._lock_progress(user_id)
        # Checked under the lock, so a parallel award for the same attempt is already visible.
        event = self._session.scalars(
            select(XpEvent).where(XpEvent.attempt_id == attempt_id)
        ).one_or_none()
        if event is None:
            event = self._award(progress, attempt_id, xp_for_score(result.overall))
        return XpAward(xp=event.amount, new_level=event.new_level)

    def reset(self, user_id: UUID) -> None:
        self._session.execute(delete(XpEvent).where(XpEvent.user_id == user_id))
        # Not deleted, because a parallel award expects the row to stay once it exists.
        self._session.execute(
            update(UserProgress)
            .where(UserProgress.user_id == user_id)
            .values(xp_total=0, streak_days=0, last_active_on=None)
        )

    def _award(self, progress: UserProgress, attempt_id: UUID, xp: int) -> XpEvent:
        event = XpEvent(
            user_id=progress.user_id,
            attempt_id=attempt_id,
            amount=xp,
            new_level=level_up(progress.xp_total, progress.xp_total + xp),
        )
        self._session.add(event)
        # Any graded attempt keeps the streak, even one too poor to earn XP: they practised.
        today = utcnow().date()
        progress.streak_days = extend_streak(progress.streak_days, progress.last_active_on, today)
        progress.last_active_on = today
        progress.xp_total += xp
        self._session.flush()
        return event

    def _lock_progress(self, user_id: UUID) -> UserProgress:
        """The user's row, created if missing, and locked until the transaction ends."""
        dialect = self._session.get_bind().dialect.name
        insert = (postgresql if dialect == "postgresql" else sqlite).insert
        self._session.execute(insert(UserProgress).values(user_id=user_id).on_conflict_do_nothing())
        return self._session.scalars(
            select(UserProgress)
            .where(UserProgress.user_id == user_id)
            .with_for_update()  # not needed on SQLite, where the insert locks the database
            .execution_options(populate_existing=True)
        ).one()
