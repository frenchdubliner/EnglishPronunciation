"""The only way one backend module may use another.

Each Protocol is implemented by `app/modules/<name>/service.py` and constructed in
`app/wiring.py`. Implementations may flush but must never commit: the caller owns the
transaction, so a grade, its SRS review and its XP are saved together or not at all.
"""

from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from uuid import UUID

from app.contracts.auth import UserRead
from app.contracts.common import Accent
from app.contracts.content import ExerciseRead, ExerciseWord
from app.contracts.gamification import XpAward
from app.contracts.practice import GradeResult


@dataclass(frozen=True, slots=True)
class GradingTarget:
    """What the learner was supposed to say."""

    accent: Accent
    words: tuple[ExerciseWord, ...]
    reference_audio: Path | None


class GradingError(Exception):
    """The recording cannot be graded. `code` ends up in AttemptRead.error_code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class AuthPort(Protocol):
    def resolve_session(self, token: str) -> UserRead | None:
        """Return the user for a valid, unexpired session token."""
        ...


class ContentPort(Protocol):
    def get_grading_target(self, exercise_id: UUID) -> GradingTarget:
        """Raise NotFoundError if the exercise does not exist."""
        ...

    def find_exercises(
        self, accent: Accent, max_level: int, phonemes: Collection[str] | None = None
    ) -> list[ExerciseRead]:
        """Unlocked exercises in recommended learning order.

        With `phonemes`, only those containing at least one of them.
        """
        ...


class GradingPort(Protocol):
    def prepare(self) -> None:
        """Load, and if necessary download, the model. Optional: `grade` does it when needed."""
        ...

    def grade(self, recording: Path, target: GradingTarget) -> GradeResult:
        """Pure computation: no database access. Raise GradingError on unusable audio."""
        ...


class SrsPort(Protocol):
    def record_attempt(
        self,
        user_id: UUID,
        attempt_id: UUID,
        exercise_id: UUID,
        accent: Accent,
        result: GradeResult,
    ) -> None:
        """Update the review schedule of every phoneme graded. Idempotent per attempt_id."""
        ...

    def reset(self, user_id: UUID) -> None:
        """Forget every sound of the user, in every accent."""
        ...


class GamificationPort(Protocol):
    def award_attempt(self, user_id: UUID, attempt_id: UUID, result: GradeResult) -> XpAward:
        """Add XP and update the streak. Idempotent: repeating returns the same award."""
        ...

    def get_level(self, user_id: UUID) -> int: ...

    def reset(self, user_id: UUID) -> None:
        """Back to level 1, without XP or streak."""
        ...
