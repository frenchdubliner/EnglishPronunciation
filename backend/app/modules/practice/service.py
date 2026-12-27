from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.contracts.ports import ContentPort
from app.contracts.practice import AttemptPage, AttemptRead, AttemptStatus
from app.core.config import get_settings
from app.core.errors import NotFoundError
from app.modules.practice.models import Attempt


class PracticeService:
    def __init__(self, session: Session, content: ContentPort) -> None:
        self._session = session
        self._content = content

    def submit(self, user_id: UUID, exercise_id: UUID, wav: bytes) -> AttemptRead:
        """Store the recording and a pending attempt. Raise NotFoundError for a bad exercise."""
        self._content.get_grading_target(exercise_id)  # raises if there is no such exercise
        id_ = uuid4()
        recording = f"recordings/{id_}.wav"
        path = get_settings().media_dir / recording
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(wav)
        attempt = Attempt(
            id=id_,
            user_id=user_id,
            exercise_id=exercise_id,
            status=AttemptStatus.PENDING,
            recording_path=recording,
        )
        self._session.add(attempt)
        try:
            self._session.flush()
        except Exception:
            path.unlink(missing_ok=True)
            raise
        return AttemptRead.model_validate(attempt)

    def get_attempt(self, user_id: UUID, attempt_id: UUID) -> AttemptRead:
        """Raise NotFoundError if missing or owned by another user."""
        attempt = self._session.get(Attempt, attempt_id)
        if attempt is None or attempt.user_id != user_id:
            raise NotFoundError("Attempt not found")
        return AttemptRead.model_validate(attempt)

    def list_attempts(
        self, user_id: UUID, exercise_id: UUID | None, limit: int, offset: int
    ) -> AttemptPage:
        """Newest first."""
        query = select(Attempt).where(Attempt.user_id == user_id)
        if exercise_id is not None:
            query = query.where(Attempt.exercise_id == exercise_id)
        total = self._session.scalar(select(func.count()).select_from(query.subquery()))
        rows = self._session.scalars(
            query.order_by(Attempt.created_at.desc(), Attempt.id).limit(limit).offset(offset)
        )
        return AttemptPage(
            items=[AttemptRead.model_validate(row) for row in rows], total=total or 0
        )
