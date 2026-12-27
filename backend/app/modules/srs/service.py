from collections import defaultdict
from dataclasses import asdict
from datetime import datetime
from statistics import fmean
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import Session

from app.contracts.common import Accent
from app.contracts.ports import ContentPort, GamificationPort
from app.contracts.practice import GradeResult
from app.contracts.srs import PhonemeMasteryRead, SoundProgress, SrsQueue
from app.core.db import utcnow
from app.modules.srs.models import UserPhonemeMastery, UserScoreHistory
from app.modules.srs.scheduling import Schedule, new_schedule, review, score_by_phoneme
from app.modules.srs.selection import select_exercises

RECENT = 5  # recordings averaged in SoundProgress; a single score says little


class SrsService:
    """Implements SrsPort."""

    def __init__(self, session: Session, content: ContentPort, levels: GamificationPort) -> None:
        self._session = session
        self._content = content
        self._levels = levels

    def get_queue(self, user_id: UUID, accent: Accent, limit: int) -> SrsQueue:
        """Exercises for the due phonemes, weakest first, then others. `limit` caps `items`."""
        now = utcnow()
        rows = self._session.scalars(
            select(UserPhonemeMastery).where(
                UserPhonemeMastery.user_id == user_id, UserPhonemeMastery.accent == accent
            )
        ).all()
        due = sorted(
            (row for row in rows if row.next_review_date <= now),
            key=lambda r: (r.last_score, r.ease_factor, r.next_review_date, r.phoneme),
        )
        exercises = self._content.find_exercises(accent, self._levels.get_level(user_id))
        return SrsQueue(
            due_phonemes=[
                PhonemeMasteryRead(
                    phoneme=row.phoneme,
                    accent=accent,
                    ease_factor=row.ease_factor,
                    repetitions=row.repetitions,
                    interval_days=row.interval_days,
                    next_review_date=row.next_review_date,
                    last_score=row.last_score,
                )
                for row in due
            ],
            items=select_exercises(
                exercises,
                due={row.phoneme: row.last_score for row in due},
                known={row.phoneme for row in rows},
                last_practised=self._last_practised(user_id, accent),
                limit=limit,
            ),
            next_review_date=min(
                (row.next_review_date for row in rows if row.next_review_date > now), default=None
            ),
        )

    def get_sounds(self, user_id: UUID, accent: Accent) -> list[SoundProgress]:
        """Every practised sound, lowest recent score first."""
        mine = (UserScoreHistory.user_id == user_id, UserScoreHistory.accent == accent)
        by_sound = {"partition_by": UserScoreHistory.phoneme}
        newest_first = (UserScoreHistory.created_at.desc(), UserScoreHistory.id)
        ranked = (
            select(
                UserScoreHistory.phoneme,
                UserScoreHistory.score,
                UserScoreHistory.model_version,
                func.count().over(**by_sound).label("attempts"),
                func.row_number().over(**by_sound, order_by=newest_first).label("rank"),
            )
            .where(*mine)
            .subquery()
        )
        history = defaultdict(list)
        for row in self._session.execute(
            select(ranked).where(ranked.c.rank <= 2 * RECENT).order_by(ranked.c.rank)
        ):
            history[row.phoneme].append(row)

        reviews = self._session.execute(
            select(UserPhonemeMastery.phoneme, UserPhonemeMastery.next_review_date).where(
                UserPhonemeMastery.user_id == user_id, UserPhonemeMastery.accent == accent
            )
        )
        sounds = []
        for phoneme, next_review_date in reviews:
            rows = history[phoneme]
            scores = [r.score for r in rows if r.model_version == rows[0].model_version]
            before = scores[RECENT:]
            sounds.append(
                SoundProgress(
                    phoneme=phoneme,
                    attempts=rows[0].attempts,
                    recent_score=round(fmean(scores[:RECENT]), 1),
                    previous_score=round(fmean(before), 1) if len(before) == RECENT else None,
                    next_review_date=next_review_date,
                )
            )
        return sorted(sounds, key=lambda s: (s.recent_score, s.phoneme))

    def _last_practised(self, user_id: UUID, accent: Accent) -> dict[UUID, datetime]:
        rows = self._session.execute(
            select(UserScoreHistory.exercise_id, func.max(UserScoreHistory.created_at))
            .where(UserScoreHistory.user_id == user_id, UserScoreHistory.accent == accent)
            .group_by(UserScoreHistory.exercise_id)
        )
        return {exercise_id: practised for exercise_id, practised in rows}

    def record_attempt(
        self,
        user_id: UUID,
        attempt_id: UUID,
        exercise_id: UUID,
        accent: Accent,
        result: GradeResult,
    ) -> None:
        recorded = select(UserScoreHistory.id).where(UserScoreHistory.attempt_id == attempt_id)
        if self._session.scalars(recorded.limit(1)).first() is not None:
            return

        scores = score_by_phoneme(result.phonemes)
        if not scores:
            return
        # The unique constraint decides if the same attempt is being recorded in parallel: this
        # waits for the other transaction, then inserts nothing.
        inserted = set(
            self._session.scalars(
                self._insert(UserScoreHistory)
                .values(
                    [
                        {
                            "user_id": user_id,
                            "attempt_id": attempt_id,
                            "exercise_id": exercise_id,
                            "accent": accent,
                            "phoneme": phoneme,
                            "score": score,
                            "model_version": result.model_version,
                        }
                        for phoneme, score in scores.items()
                    ]
                )
                .on_conflict_do_nothing()
                .returning(UserScoreHistory.phoneme)
            )
        )
        if not inserted:
            return

        for row in self._lock_mastery(user_id, accent, {p: scores[p] for p in sorted(inserted)}):
            schedule = Schedule(
                ease_factor=row.ease_factor,
                repetitions=row.repetitions,
                interval_days=row.interval_days,
                failures=row.failures,
                next_review_date=row.next_review_date,
            )
            # The time is read after the lock, so it is never before a parallel attempt's.
            updated = review(schedule, scores[row.phoneme], utcnow())
            for name, value in asdict(updated).items():
                setattr(row, name, value)
            row.last_score = scores[row.phoneme]
        self._session.flush()

    def reset(self, user_id: UUID) -> None:
        for table in (UserScoreHistory, UserPhonemeMastery):
            self._session.execute(delete(table).where(table.user_id == user_id))

    def _lock_mastery(
        self, user_id: UUID, accent: Accent, scores: dict[str, float]
    ) -> list[UserPhonemeMastery]:
        """Rows for these sounds, created if new, and locked until the transaction ends.

        Both statements visit the sounds in a fixed order, so parallel attempts cannot deadlock.
        """
        start = asdict(new_schedule(utcnow()))
        self._session.execute(
            self._insert(UserPhonemeMastery)
            .values(
                [
                    {
                        "user_id": user_id,
                        "accent": accent,
                        "phoneme": phoneme,
                        "last_score": score,
                        **start,
                    }
                    for phoneme, score in scores.items()
                ]
            )
            .on_conflict_do_nothing()
        )
        return list(
            self._session.scalars(
                select(UserPhonemeMastery)
                .where(
                    UserPhonemeMastery.user_id == user_id,
                    UserPhonemeMastery.accent == accent,
                    UserPhonemeMastery.phoneme.in_(scores),
                )
                .order_by(UserPhonemeMastery.phoneme)
                .with_for_update()  # not needed on SQLite, where the insert locks the database
                .execution_options(populate_existing=True)
            )
        )

    def _insert(self, table: type) -> postgresql.Insert | sqlite.Insert:
        """INSERT with ON CONFLICT, which SQLAlchemy provides per database."""
        dialect = self._session.get_bind().dialect.name
        return (postgresql if dialect == "postgresql" else sqlite).insert(table)
