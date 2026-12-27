from collections.abc import Collection
from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session

from app.contracts.common import Accent
from app.contracts.content import ExerciseKind, ExercisePage, ExerciseRead, PhonemeRead
from app.contracts.ports import GradingTarget


class ContentService:
    """Implements ContentPort."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def list_phonemes(self, accent: Accent) -> list[PhonemeRead]:
        raise NotImplementedError("content.list_phonemes")

    def list_exercises(
        self,
        accent: Accent,
        kind: ExerciseKind | None,
        level: int | None,
        limit: int,
        offset: int,
    ) -> ExercisePage:
        raise NotImplementedError("content.list_exercises")

    def get_exercise(self, exercise_id: UUID) -> ExerciseRead:
        raise NotImplementedError("content.get_exercise")

    def get_reference_audio(self, exercise_id: UUID) -> Path:
        """Raise NotFoundError if the exercise has no reference recording."""
        raise NotImplementedError("content.get_reference_audio")

    def get_grading_target(self, exercise_id: UUID) -> GradingTarget:
        raise NotImplementedError("content.get_grading_target")

    def find_exercises(
        self, accent: Accent, max_level: int, phonemes: Collection[str] | None = None
    ) -> list[ExerciseRead]:
        raise NotImplementedError("content.find_exercises")
