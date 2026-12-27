from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response

from app.contracts.auth import (
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    RegisterRequest,
    RegistrationConfirm,
    UserRead,
    UserUpdate,
)
from app.contracts.common import ErrorResponse
from app.core.config import get_settings
from app.core.db import SessionDep
from app.core.mail import send_mail
from app.modules.auth import emails
from app.modules.auth.service import AuthService
from app.wiring import CurrentUser

router = APIRouter(prefix="/auth", tags=["auth"], responses={401: {"model": ErrorResponse}})


def get_service(session: SessionDep) -> AuthService:
    return AuthService(session)


Service = Annotated[AuthService, Depends(get_service)]


def _set_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        settings.session_cookie,
        token,
        max_age=settings.session_ttl_days * 86_400,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )


@router.post("/register", status_code=202)
def register(data: RegisterRequest, service: Service, background: BackgroundTasks) -> None:
    """Email a link that completes the registration. There is no account until it is confirmed.

    The response is the same whether or not the email already has an account.
    """
    if registration := service.register(data):
        if registration.account_exists:
            mail = emails.account_exists()
        else:
            mail = emails.verify_email(registration.token)
        background.add_task(send_mail, data.email, *mail)


@router.post("/register/confirm", status_code=201, responses={400: {"model": ErrorResponse}})
def confirm_registration(
    data: RegistrationConfirm, response: Response, service: Service
) -> UserRead:
    """Create the account and log in (sets the session cookie)."""
    user, token = service.confirm_registration(data)
    _set_cookie(response, token)
    return user


@router.post("/login")
def login(data: LoginRequest, response: Response, service: Service) -> UserRead:
    """Log in (sets the session cookie)."""
    user, token = service.login(data)
    _set_cookie(response, token)
    return user


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, service: Service) -> None:
    cookie = get_settings().session_cookie
    if token := request.cookies.get(cookie):
        service.logout(token)
    response.delete_cookie(cookie)


@router.post("/password-reset", status_code=202)
def request_password_reset(
    data: PasswordResetRequest, service: Service, background: BackgroundTasks
) -> None:
    """Email a reset link. The response is the same whether or not the account exists."""
    if token := service.request_password_reset(data.email):
        background.add_task(send_mail, data.email, *emails.reset_password(token))


@router.post("/password-reset/confirm", status_code=204, responses={400: {"model": ErrorResponse}})
def confirm_password_reset(data: PasswordResetConfirm, service: Service) -> None:
    """Set a new password with the emailed token. Logs out every device."""
    service.reset_password(data)


@router.get("/me")
def get_me(user: CurrentUser) -> UserRead:
    return user


@router.patch("/me")
def update_me(data: UserUpdate, user: CurrentUser, service: Service) -> UserRead:
    return service.update_user(user.id, data)
