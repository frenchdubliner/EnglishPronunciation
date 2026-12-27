from datetime import date
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAtMixin, IdMixin


class UserProgress(Base):
    """Created on first award. Level is derived from xp_total, not stored."""

    __tablename__ = "user_progress"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    xp_total: Mapped[int] = mapped_column(default=0)
    streak_days: Mapped[int] = mapped_column(default=0)
    last_active_on: Mapped[date | None]


class XpEvent(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "xp_events"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # Unique, so regrading or retrying an attempt cannot award XP twice.
    attempt_id: Mapped[UUID] = mapped_column(
        ForeignKey("attempts.id", ondelete="CASCADE"), unique=True
    )
    amount: Mapped[int]
    # Stored, so that repeating an award can return the same level-up.
    new_level: Mapped[int | None]
