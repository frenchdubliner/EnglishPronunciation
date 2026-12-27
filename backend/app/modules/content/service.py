from collections.abc import Collection
from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.contracts.common import Accent
from app.contracts.content import (
    ExerciseKind,
    ExercisePage,
    ExerciseRead,
    ExerciseWord,
    PhonemeRead,
)
from app.contracts.ports import GradingTarget
from app.core.config import get_settings
from app.core.errors import NotFoundError
from app.modules.content.models import Exercise, Phoneme

LEARNING_ORDER = (Exercise.level, Exercise.position)


class ContentService:
    """Implements ContentPort."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def list_phonemes(self, accent: Accent) -> list[PhonemeRead]:
        rows = self._session.scalars(
            select(Phoneme).where(Phoneme.accent == accent).order_by(Phoneme.symbol)
        )
        return [PhonemeRead.model_validate(row) for row in rows]

    def list_exercises(
        self,
        accent: Accent,
        kind: ExerciseKind | None,
        level: int | None,
        limit: int,
        offset: int,
    ) -> ExercisePage:
        query = select(Exercise).where(Exercise.accent == accent, Exercise.active)
        if kind is not None:
            query = query.where(Exercise.kind == kind)
        if level is not None:
            query = query.where(Exercise.level == level)
        total = self._session.scalar(select(func.count()).select_from(query.subquery()))
        rows = self._session.scalars(query.order_by(*LEARNING_ORDER).limit(limit).offset(offset))
        return ExercisePage(items=[_read(row) for row in rows], total=total or 0)

    def get_exercise(self, exercise_id: UUID) -> ExerciseRead:
        return _read(self._get(exercise_id))

    def get_reference_audio(self, exercise_id: UUID) -> Path:
        """Raise NotFoundError if the exercise has no reference recording."""
        path = _audio_path(self._get(exercise_id))
        if path is None or not path.is_file():
            raise NotFoundError("This exercise has no reference recording")
        return path

    def get_grading_target(self, exercise_id: UUID) -> GradingTarget:
        row = self._get(exercise_id)
        return GradingTarget(
            accent=Accent(row.accent),
            words=tuple(ExerciseWord.model_validate(word) for word in row.words),
            reference_audio=_audio_path(row),
        )

    def find_exercises(
        self, accent: Accent, max_level: int, phonemes: Collection[str] | None = None
    ) -> list[ExerciseRead]:
        rows = self._session.scalars(
            select(Exercise)
            .where(Exercise.accent == accent, Exercise.level <= max_level, Exercise.active)
            .order_by(*LEARNING_ORDER)
        )
        wanted = None if phonemes is None else set(phonemes)
        return [
            _read(row)
            for row in rows
            if wanted is None or any(wanted.intersection(w["phonemes"]) for w in row.words)
        ]

    def _get(self, exercise_id: UUID) -> Exercise:
        """Includes inactive exercises, which learners may still have in their history."""
        row = self._session.get(Exercise, exercise_id)
        if row is None:
            raise NotFoundError("Exercise not found")
        return row


def _read(row: Exercise) -> ExerciseRead:
    return ExerciseRead(
        id=row.id,
        kind=ExerciseKind(row.kind),
        accent=Accent(row.accent),
        level=row.level,
        text=row.text,
        words=[ExerciseWord.model_validate(word) for word in row.words],
        has_reference_audio=row.reference_audio_path is not None,
    )


def _audio_path(row: Exercise) -> Path | None:
    if row.reference_audio_path is None:
        return None
    return get_settings().media_dir / row.reference_audio_path
