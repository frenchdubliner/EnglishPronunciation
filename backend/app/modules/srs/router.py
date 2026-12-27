from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.contracts.common import Accent, ErrorResponse
from app.contracts.ports import ContentPort, GamificationPort
from app.contracts.srs import SoundProgress, SrsQueue
from app.core.db import SessionDep
from app.modules.srs.service import SrsService
from app.wiring import CurrentUser, get_content, get_gamification

router = APIRouter(prefix="/srs", tags=["srs"], responses={401: {"model": ErrorResponse}})


def get_service(
    session: SessionDep,
    content: Annotated[ContentPort, Depends(get_content)],
    levels: Annotated[GamificationPort, Depends(get_gamification)],
) -> SrsService:
    return SrsService(session, content, levels)


Service = Annotated[SrsService, Depends(get_service)]


@router.get("/queue")
def get_srs_queue(
    user: CurrentUser,
    service: Service,
    accent: Annotated[Accent | None, Query(description="Defaults to the user's accent")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> SrsQueue:
    return service.get_queue(user.id, accent or user.target_accent, limit)


@router.get("/sounds")
def get_sounds(
    user: CurrentUser,
    service: Service,
    accent: Annotated[Accent | None, Query(description="Defaults to the user's accent")] = None,
) -> list[SoundProgress]:
    """Every sound practised so far, lowest recent score first."""
    return service.get_sounds(user.id, accent or user.target_accent)
