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


class AudioSpan(Schema):
    start_ms: int = Field(ge=0)
    end_ms: int = Field(ge=0)


class ExerciseWord(Schema):
    text: str = Field(examples=["nurse"])
    phonemes: list[str] = Field(min_length=1, examples=[["n", "ɜː", "s"]])
    reference_span: AudioSpan | None = Field(
        default=None, description="Where the word is in the reference recording, if there is one"
    )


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
