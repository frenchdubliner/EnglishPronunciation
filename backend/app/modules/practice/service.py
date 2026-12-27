from uuid import UUID

from sqlalchemy.orm import Session

from app.contracts.practice import AttemptPage, AttemptRead


class PracticeService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def submit(self, user_id: UUID, exercise_id: UUID, wav: bytes) -> AttemptRead:
        """Store the recording and a pending attempt. Raise NotFoundError for a bad exercise."""
        raise NotImplementedError("practice.submit")

    def get_attempt(self, user_id: UUID, attempt_id: UUID) -> AttemptRead:
        """Raise NotFoundError if missing or owned by another user."""
        raise NotImplementedError("practice.get_attempt")

    def list_attempts(
        self, user_id: UUID, exercise_id: UUID | None, limit: int, offset: int
    ) -> AttemptPage:
        """Newest first."""
        raise NotImplementedError("practice.list_attempts")


def grade_attempt(attempt_id: UUID) -> None:
    """Background task: grade one pending attempt. Runs outside the request.

    To implement, using the providers in app/wiring.py and new_session():
      1. Load the attempt and ContentPort.get_grading_target; close that session.
      2. GradingPort.grade, with no session open: it is slow and would hold a DB lock.
      3. In one transaction: store the result, SrsPort.record_attempt,
         GamificationPort.award_attempt, set status to graded.
      4. On GradingError set status to failed with its code; on any other exception log
         it and use "internal_error". Never leave an attempt pending.
      5. Delete the recording unless Settings.keep_recordings.
    """
    raise NotImplementedError("practice.grade_attempt")
