from datetime import datetime

from pydantic import Field

from app.contracts.common import Accent, Schema, Score
from app.contracts.content import ExerciseRead


class PhonemeMasteryRead(Schema):
    """Review state of one sound, in one accent, for the current user."""

    phoneme: str = Field(examples=["ɜː"])
    accent: Accent
    ease_factor: float
    repetitions: int = Field(ge=0, description="Consecutive passes")
    interval_days: float = Field(ge=0)
    next_review_date: datetime = Field(description="A time, so a failed sound can be due at once")
    last_score: Score


class SoundProgress(Schema):
    """How the current user has been doing on one sound, in one accent."""

    phoneme: str = Field(examples=["ɜː"])
    attempts: int = Field(ge=1, description="Graded recordings containing the sound")
    recent_score: Score = Field(description="Average of the last 5 recordings or fewer")
    previous_score: Score | None = Field(
        description="Average of the 5 recordings before those; null until there are that many"
    )
    next_review_date: datetime


class PracticeItem(Schema):
    exercise: ExerciseRead
    target_phonemes: list[str] = Field(
        description="Due sounds this exercise trains; empty for new or extra practice"
    )


class SrsQueue(Schema):
    """What to practise now."""

    due_phonemes: list[PhonemeMasteryRead] = Field(description="Weakest first")
    items: list[PracticeItem] = Field(description="In practice order")
    next_review_date: datetime | None = Field(description="Earliest review not due yet")
