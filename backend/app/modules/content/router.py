from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse

from app.contracts.common import Accent, ErrorResponse
from app.contracts.content import ExerciseKind, ExercisePage, ExerciseRead, PhonemeRead
from app.core.db import SessionDep
from app.modules.content.service import ContentService
from app.wiring import get_current_user

router = APIRouter(
    tags=["content"],
    dependencies=[Depends(get_current_user)],
    responses={401: {"model": ErrorResponse}},
)


def get_service(session: SessionDep) -> ContentService:
    return ContentService(session)


Service = Annotated[ContentService, Depends(get_service)]


@router.get("/phonemes")
def list_phonemes(accent: Accent, service: Service) -> list[PhonemeRead]:
    return service.list_phonemes(accent)


@router.get("/exercises")
def list_exercises(
    accent: Accent,
    service: Service,
    kind: ExerciseKind | None = None,
    level: Annotated[int | None, Query(ge=1)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ExercisePage:
    return service.list_exercises(accent, kind, level, limit, offset)


@router.get("/exercises/{exercise_id}", responses={404: {"model": ErrorResponse}})
def get_exercise(exercise_id: UUID, service: Service) -> ExerciseRead:
    return service.get_exercise(exercise_id)


@router.get(
    "/exercises/{exercise_id}/reference-audio",
    response_class=FileResponse,
    responses={
        200: {"content": {"audio/wav": {"schema": {"type": "string", "format": "binary"}}}},
        404: {"model": ErrorResponse},
    },
)
def get_reference_audio(exercise_id: UUID, service: Service) -> FileResponse:
    return FileResponse(
        service.get_reference_audio(exercise_id),
        media_type="audio/wav",
        headers={"Cache-Control": "private, max-age=3600"},
    )
