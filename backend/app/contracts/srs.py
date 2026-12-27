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


class PracticeItem(Schema):
    exercise: ExerciseRead
    target_phonemes: list[str] = Field(
        description="Due sounds this exercise trains; empty when it introduces new ones"
    )


class SrsQueue(Schema):
    """What to practise now."""

    due_phonemes: list[PhonemeMasteryRead] = Field(description="Weakest first")
    items: list[PracticeItem] = Field(description="In practice order")
    next_review_date: datetime | None = Field(description="Earliest review not due yet")
