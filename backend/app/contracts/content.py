from enum import StrEnum
from uuid import UUID

from pydantic import Field

from app.contracts.common import Accent, Schema


class ExerciseKind(StrEnum):
    PHONEME = "phoneme"
    WORD = "word"
    SENTENCE = "sentence"


class PhonemeRead(Schema):
    accent: Accent
    symbol: str = Field(description="IPA symbol", examples=["ɜː"])
    example_word: str = Field(examples=["nurse"])
    tip: str | None = Field(description="Articulation hint shown to the learner")


class ExerciseWord(Schema):
    text: str = Field(examples=["nurse"])
    phonemes: list[str] = Field(min_length=1, examples=[["n", "ɜː", "s"]])


class ExerciseRead(Schema):
    """An exercise belongs to one accent; the same sentence in RP and GA is two exercises."""

    id: UUID
    kind: ExerciseKind
    accent: Accent
    level: int = Field(ge=1, description="User level at which the exercise unlocks")
    text: str
    words: list[ExerciseWord]
    has_reference_audio: bool


class ExercisePage(Schema):
    items: list[ExerciseRead]
    total: int
