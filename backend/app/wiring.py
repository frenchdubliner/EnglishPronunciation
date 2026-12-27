"""Composition root: the only place that maps ports to implementations.

Implementations are imported lazily because modules import this file for their
dependencies. Tests replace any of these through `app.dependency_overrides`.
"""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Request

from app.contracts.auth import UserRead
from app.contracts.ports import AuthPort, ContentPort, GamificationPort, GradingPort, SrsPort
from app.core.config import get_settings
from app.core.db import SessionDep
from app.core.errors import NotAuthenticatedError


def get_auth(session: SessionDep) -> AuthPort:
    from app.modules.auth.service import AuthService

    return AuthService(session)


def get_content(session: SessionDep) -> ContentPort:
    from app.modules.content.service import ContentService

    return ContentService(session)


@lru_cache
def get_grading() -> GradingPort:
    """One instance per process, so the model is loaded once."""
    from app.modules.grading.service import GradingService

    return GradingService(get_settings())


def get_gamification(session: SessionDep) -> GamificationPort:
    from app.modules.gamification.service import GamificationService

    return GamificationService(session)


def get_srs(session: SessionDep) -> SrsPort:
    from app.modules.srs.service import SrsService

    return SrsService(session, content=get_content(session), levels=get_gamification(session))


def get_current_user(request: Request, auth: Annotated[AuthPort, Depends(get_auth)]) -> UserRead:
    token = request.cookies.get(get_settings().session_cookie)
    user = auth.resolve_session(token) if token else None
    if user is None:
        raise NotAuthenticatedError("Log in to continue")
    return user


CurrentUser = Annotated[UserRead, Depends(get_current_user)]
