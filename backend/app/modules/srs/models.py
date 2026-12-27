from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAtMixin, IdMixin


class UserPhonemeMastery(Base):
    """Review state for one user and one sound in one accent. See scheduling.py."""

    __tablename__ = "user_phoneme_mastery"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    accent: Mapped[str] = mapped_column(String(16), primary_key=True)
    phoneme: Mapped[str] = mapped_column(String(8), primary_key=True)
    ease_factor: Mapped[float]
    repetitions: Mapped[int]
    interval_days: Mapped[float]
    # Consecutive, since the last score that was not a failure.
    failures: Mapped[int]
    next_review_date: Mapped[datetime]
    last_score: Mapped[float]


class UserScoreHistory(IdMixin, CreatedAtMixin, Base):
    """One row per attempt and distinct sound. Also what makes recording idempotent."""

    __tablename__ = "user_score_history"
    __table_args__ = (
        UniqueConstraint("attempt_id", "phoneme"),
        Index("ix_user_score_history_user_sound", "user_id", "accent", "phoneme", "created_at"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    attempt_id: Mapped[UUID] = mapped_column(ForeignKey("attempts.id", ondelete="CASCADE"))
    exercise_id: Mapped[UUID] = mapped_column(ForeignKey("exercises.id", ondelete="CASCADE"))
    accent: Mapped[str] = mapped_column(String(16))
    phoneme: Mapped[str] = mapped_column(String(8))
    score: Mapped[float]
    # Scores are only comparable within one version.
    model_version: Mapped[str] = mapped_column(Text)
