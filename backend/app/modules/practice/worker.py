"""Grades attempts one at a time, on a thread of its own.

One at a time because each grading uses gigabytes of memory and every CPU core. On its own thread
because waiting attempts would otherwise occupy the threads that answer requests.
"""

import logging
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID

from sqlalchemy import select

from app.contracts.ports import GradingError, GradingTarget
from app.contracts.practice import AttemptStatus, GradeResult
from app.core.config import get_settings
from app.core.db import new_session
from app.modules.practice.models import Attempt
from app.wiring import get_content, get_gamification, get_grading, get_srs

logger = logging.getLogger("uvicorn.error")  # shown by uvicorn without extra configuration

_executor: ThreadPoolExecutor | None = None


def start() -> None:
    """Call once when the application starts, before it accepts requests."""
    global _executor
    _fail_interrupted()
    _executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="grading")
    if get_settings().preload_model:
        _executor.submit(_preload)


def stop() -> None:
    """Finish the attempt being graded and drop the rest; start() reports those as failed."""
    global _executor
    if _executor is not None:
        _executor.shutdown(cancel_futures=True)
        _executor = None


def enqueue(attempt_id: UUID) -> None:
    """Call after the attempt is committed."""
    if _executor is None:
        raise RuntimeError("The grading worker is not running")
    _executor.submit(grade_attempt, attempt_id)


def grade_attempt(attempt_id: UUID) -> None:
    """Grade one pending attempt. Never raises and never leaves it pending."""
    try:
        _grade(attempt_id)
    except GradingError as exc:
        _fail(attempt_id, exc.code)
    except ImportError:
        logger.exception("Grading needs the ML packages: set BACKEND_EXTRAS=postgres,ml")
        _fail(attempt_id, "grading_unavailable")
    except Exception:
        logger.exception("Could not grade attempt %s", attempt_id)
        _fail(attempt_id, "internal_error")


def _grade(attempt_id: UUID) -> None:
    with new_session() as session:
        attempt = session.get(Attempt, attempt_id)
        if attempt is None or attempt.status != AttemptStatus.PENDING:
            return
        assert attempt.recording_path is not None
        recording = get_settings().media_dir / attempt.recording_path
        target = get_content(session).get_grading_target(attempt.exercise_id)

    # No session is open here: grading takes seconds and must not hold a database lock.
    result = get_grading().grade(recording, target)
    _save(attempt_id, target, result)


def _save(attempt_id: UUID, target: GradingTarget, result: GradeResult) -> None:
    """The grade, its reviews and its XP are saved together or not at all."""
    with new_session() as session, session.begin():
        attempt = session.get(Attempt, attempt_id)
        if attempt is None:  # the account was deleted meanwhile
            return
        # Always in this order, so that parallel attempts cannot deadlock on PostgreSQL.
        get_srs(session).record_attempt(
            attempt.user_id, attempt.id, attempt.exercise_id, target.accent, result
        )
        award = get_gamification(session).award_attempt(attempt.user_id, attempt.id, result)
        attempt.status = AttemptStatus.GRADED
        attempt.result = result.model_dump(mode="json")
        attempt.overall_score = result.overall
        attempt.xp_awarded = award.xp
        attempt.new_level = award.new_level
        recording = _release_recording(attempt)
    delete_recording(recording)


def _fail(attempt_id: UUID, code: str) -> None:
    try:
        with new_session() as session, session.begin():
            attempt = session.get(Attempt, attempt_id)
            if attempt is None or attempt.status != AttemptStatus.PENDING:
                return
            attempt.status = AttemptStatus.FAILED
            attempt.error_code = code
            recording = _release_recording(attempt)
        delete_recording(recording)
    except Exception:  # for example, the database is down; start() will clean up
        logger.exception("Could not mark attempt %s as failed", attempt_id)


def _fail_interrupted() -> None:
    """Attempts still pending at startup were lost when the previous process ended."""
    with new_session() as session:
        pending = session.scalars(
            select(Attempt.id).where(Attempt.status == AttemptStatus.PENDING)
        ).all()
    for attempt_id in pending:
        _fail(attempt_id, "internal_error")


def _release_recording(attempt: Attempt) -> str | None:
    """Return the recording to delete once this is committed, or None to keep it."""
    if get_settings().keep_recordings:
        return None
    recording, attempt.recording_path = attempt.recording_path, None
    return recording


def delete_recording(recording: str | None) -> None:
    if recording is None:
        return
    try:
        (get_settings().media_dir / recording).unlink(missing_ok=True)
    except OSError:
        logger.exception("Could not delete recording %s", recording)


def _preload() -> None:
    try:
        get_grading().prepare()
        logger.info("The grading model is ready")
    except Exception:
        logger.exception("Could not load the grading model; will retry with the first attempt")
