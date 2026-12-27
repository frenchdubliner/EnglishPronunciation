from typing import Annotated

from fastapi import APIRouter, Depends

from app.contracts.common import ErrorResponse
from app.contracts.gamification import ProgressRead
from app.core.db import SessionDep
from app.modules.gamification.service import GamificationService
from app.wiring import CurrentUser

router = APIRouter(tags=["gamification"], responses={401: {"model": ErrorResponse}})


def get_service(session: SessionDep) -> GamificationService:
    return GamificationService(session)


@router.get("/progress")
def get_progress(
    user: CurrentUser, service: Annotated[GamificationService, Depends(get_service)]
) -> ProgressRead:
    return service.get_progress(user.id)
