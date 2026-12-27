from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, UploadFile

from app.contracts.common import ErrorResponse
from app.contracts.ports import ContentPort, GamificationPort, SrsPort
from app.contracts.practice import AttemptPage, AttemptRead
from app.core.config import get_settings
from app.core.db import SessionDep
from app.core.errors import PayloadTooLargeError
from app.modules.practice import worker
from app.modules.practice.service import PracticeService
from app.wiring import CurrentUser, get_content, get_gamification, get_srs

router = APIRouter(prefix="/attempts", tags=["practice"], responses={401: {"model": ErrorResponse}})


def get_service(
    session: SessionDep,
    content: Annotated[ContentPort, Depends(get_content)],
    srs: Annotated[SrsPort, Depends(get_srs)],
    gamification: Annotated[GamificationPort, Depends(get_gamification)],
) -> PracticeService:
    return PracticeService(session, content, srs, gamification)


Service = Annotated[PracticeService, Depends(get_service)]


@router.post(
    "",
    status_code=202,
    responses={404: {"model": ErrorResponse}, 413: {"model": ErrorResponse}},
)
def create_attempt(
    user: CurrentUser,
    service: Service,
    background: BackgroundTasks,
    exercise_id: Annotated[UUID, Form()],
    audio: Annotated[UploadFile, File(description="16 kHz mono 16-bit PCM WAV")],
) -> AttemptRead:
    """Submit a recording. Grading is asynchronous: poll the attempt until it leaves 'pending'."""
    limit = get_settings().max_upload_bytes
    wav = audio.file.read(limit + 1)
    if len(wav) > limit:
        raise PayloadTooLargeError(f"Recording exceeds {limit} bytes")
    attempt = service.submit(user.id, exercise_id, wav)
    background.add_task(worker.enqueue, attempt.id)  # runs after the commit
    return attempt


@router.get("")
def list_attempts(
    user: CurrentUser,
    service: Service,
    exercise_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AttemptPage:
    return service.list_attempts(user.id, exercise_id, limit, offset)


@router.delete("", status_code=204)
def reset_progress(user: CurrentUser, service: Service, background: BackgroundTasks) -> None:
    """Delete every attempt, sound score, review and XP of the user, in every accent."""
    for recording in service.reset(user.id):
        background.add_task(worker.delete_recording, recording)  # runs after the commit


@router.get("/{attempt_id}", responses={404: {"model": ErrorResponse}})
def get_attempt(attempt_id: UUID, user: CurrentUser, service: Service) -> AttemptRead:
    return service.get_attempt(user.id, attempt_id)
