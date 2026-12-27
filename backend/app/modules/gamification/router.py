from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.contracts.common import ErrorResponse
from app.contracts.gamification import DayActivity, ProgressRead
from app.core.db import SessionDep
from app.modules.gamification.service import GamificationService
from app.wiring import CurrentUser

router = APIRouter(tags=["gamification"], responses={401: {"model": ErrorResponse}})


def get_service(session: SessionDep) -> GamificationService:
    return GamificationService(session)


Service = Annotated[GamificationService, Depends(get_service)]


@router.get("/progress")
def get_progress(user: CurrentUser, service: Service) -> ProgressRead:
    return service.get_progress(user.id)


@router.get("/progress/activity")
def get_activity(
    user: CurrentUser, service: Service, days: Annotated[int, Query(ge=1, le=90)] = 14
) -> list[DayActivity]:
    """One entry per day up to today, oldest first."""
    return service.get_activity(user.id, days)
