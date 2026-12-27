from typing import Any

from sqlalchemy import JSON, CheckConstraint, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, IdMixin


class Phoneme(Base):
    __tablename__ = "phonemes"

    accent: Mapped[str] = mapped_column(String(16), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(8), primary_key=True)
    example_word: Mapped[str] = mapped_column(String(64))


class Exercise(IdMixin, Base):
    __tablename__ = "exercises"
    __table_args__ = (
        CheckConstraint("level >= 1", name="level_positive"),
        Index("ix_exercises_accent_level", "accent", "level"),
    )

    kind: Mapped[str] = mapped_column(String(16))
    accent: Mapped[str] = mapped_column(String(16))
    level: Mapped[int]
    # Learning order within a level.
    position: Mapped[int] = mapped_column(default=0)
    # False once removed from the content: past attempts still refer to it.
    active: Mapped[bool] = mapped_column(default=True)
    text: Mapped[str] = mapped_column(Text)
    # list[ExerciseWord] as JSON.
    words: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    # Relative to Settings.media_dir.
    reference_audio_path: Mapped[str | None] = mapped_column(String(255))
