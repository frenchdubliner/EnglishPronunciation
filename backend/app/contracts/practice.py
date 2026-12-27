from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import Field

from app.contracts.common import Schema, Score


class AttemptStatus(StrEnum):
    PENDING = "pending"
    GRADED = "graded"
    FAILED = "failed"


class PhonemeScore(Schema):
    word_index: int = Field(ge=0, description="Index into ExerciseRead.words")
    phoneme_index: int = Field(ge=0, description="Index into ExerciseWord.phonemes")
    expected: str
    heard: str | None = Field(description="Most likely phoneme; null if it was not pronounced")
    score: Score
    start_ms: int = Field(ge=0)
    end_ms: int = Field(ge=0)


class GradeResult(Schema):
    overall: Score
    pronunciation: Score = Field(description="From Wav2Vec2 phoneme posteriors")
    prosody: Score | None = Field(
        description="From DTW against the reference recording; null if there is none"
    )
    phonemes: list[PhonemeScore]
    model_version: str = Field(description="Scores are only comparable within one version")


class AttemptRead(Schema):
    id: UUID
    exercise_id: UUID
    status: AttemptStatus
    created_at: datetime
    result: GradeResult | None = Field(description="Set only when status is 'graded'")
    xp_awarded: int | None = Field(description="Set only when status is 'graded'")
    new_level: int | None = Field(description="The level reached, if this attempt was a level-up")
    error_code: str | None = Field(description="Set only when status is 'failed'")


class AttemptPage(Schema):
    items: list[AttemptRead]
    total: int
