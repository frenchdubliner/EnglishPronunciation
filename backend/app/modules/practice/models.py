from typing import Any
from uuid import UUID

from sqlalchemy import JSON, Float, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAtMixin, IdMixin


class Attempt(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "attempts"
    __table_args__ = (Index("ix_attempts_user_id_created_at", "user_id", "created_at"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    exercise_id: Mapped[UUID] = mapped_column(ForeignKey("exercises.id"), index=True)
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    # Relative to Settings.media_dir. Null once the recording has been deleted.
    recording_path: Mapped[str | None] = mapped_column(String(255))
    # Copy of result["overall"], so history can be sorted and aggregated in SQL.
    overall_score: Mapped[float | None] = mapped_column(Float)
    # GradeResult as JSON.
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True))
    xp_awarded: Mapped[int | None]
    new_level: Mapped[int | None]
    error_code: Mapped[str | None] = mapped_column(String(64))
