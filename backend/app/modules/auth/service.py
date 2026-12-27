import hashlib
import secrets
from dataclasses import dataclass
from datetime import timedelta
from functools import lru_cache
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.contracts.auth import (
    LoginRequest,
    PasswordResetConfirm,
    RegisterRequest,
    RegistrationConfirm,
    UserRead,
    UserUpdate,
)
from app.core.config import get_settings
from app.core.db import utcnow
from app.core.errors import (
    InvalidLinkError,
    NotAuthenticatedError,
    NotFoundError,
)
from app.modules.auth.models import AuthSession, PasswordResetToken, PendingRegistration, User

# Per email address and kind of email.
EMAIL_COOLDOWN = timedelta(minutes=2)

_hasher = PasswordHasher()


def _new_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    return token, _hash_token(token)


def _hash_token(token: str) -> str:
    # A fast hash is enough: tokens are random, unlike passwords.
    return hashlib.sha256(token.encode()).hexdigest()


@lru_cache
def _dummy_hash() -> str:
    return _hasher.hash(secrets.token_urlsafe(16))


@dataclass(frozen=True, slots=True)
class Registration:
    token: str
    account_exists: bool


class AuthService:
    """Implements AuthPort."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def register(self, data: RegisterRequest) -> Registration | None:
        """Store a pending registration, or return None if one was made moments ago.

        The caller must not reveal the outcome: it would disclose who has an account.
        """
        password_hash = _hasher.hash(data.password)  # always, to keep response times alike
        now = utcnow()
        self._session.execute(
            delete(PendingRegistration).where(PendingRegistration.expires_at <= now)
        )
        recent = select(PendingRegistration.id).where(
            PendingRegistration.email == data.email,
            PendingRegistration.created_at > now - EMAIL_COOLDOWN,
        )
        if self._session.scalars(recent.limit(1)).first():
            return None
        token, token_hash = _new_token()
        # Also stored when the account exists, so the cooldown covers that email too.
        self._session.add(
            PendingRegistration(
                email=data.email,
                password_hash=password_hash,
                target_accent=data.target_accent,
                token_hash=token_hash,
                expires_at=now + timedelta(hours=get_settings().registration_ttl_hours),
            )
        )
        return Registration(token=token, account_exists=self._find(data.email) is not None)

    def confirm_registration(self, data: RegistrationConfirm) -> tuple[UserRead, str]:
        """Create the account and return it with a session token.

        The password is required because the link alone is not enough: someone could register
        another person's email and wait for them to click, leaving an account both can open.
        Raise InvalidLinkError or NotAuthenticatedError.
        """
        pending = self._session.scalar(
            select(PendingRegistration).where(
                PendingRegistration.token_hash == _hash_token(data.token),
                PendingRegistration.expires_at > utcnow(),
            )
        )
        if pending is None:
            raise InvalidLinkError("This link is invalid or has expired")
        try:
            _hasher.verify(pending.password_hash, data.password)
        except VerifyMismatchError as exc:
            raise NotAuthenticatedError("Wrong password") from exc

        user = User(
            email=pending.email,
            password_hash=pending.password_hash,
            target_accent=pending.target_accent,
        )
        self._session.add(user)
        try:
            self._session.flush()
        except IntegrityError as exc:  # the account already exists
            raise InvalidLinkError("This link is invalid or has expired") from exc
        self._session.execute(
            delete(PendingRegistration).where(PendingRegistration.email == user.email)
        )
        return UserRead.model_validate(user), self._start_session(user.id)

    def login(self, data: LoginRequest) -> tuple[UserRead, str]:
        """Return the user and a session token. Raise NotAuthenticatedError on a mismatch."""
        user = self._find(data.email)
        # Always verify a hash, so response time does not reveal which emails exist.
        stored = user.password_hash if user else _dummy_hash()
        try:
            _hasher.verify(stored, data.password)
        except VerifyMismatchError:
            user = None
        if user is None:
            raise NotAuthenticatedError("Wrong email or password")
        if _hasher.check_needs_rehash(stored):
            user.password_hash = _hasher.hash(data.password)
        return UserRead.model_validate(user), self._start_session(user.id)

    def logout(self, token: str) -> None:
        self._session.execute(
            delete(AuthSession).where(AuthSession.token_hash == _hash_token(token))
        )

    def request_password_reset(self, email: str) -> str | None:
        """Return a reset token to email, or None if nothing should be sent.

        The caller must not reveal which: that would disclose who has an account.
        """
        user = self._find(email)
        if user is None:
            return None
        now = utcnow()
        # Stops someone from flooding a user's inbox or using up the SMTP quota.
        recent = select(PasswordResetToken.id).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.created_at > now - EMAIL_COOLDOWN,
        )
        if self._session.scalars(recent.limit(1)).first():
            return None
        self._session.execute(
            delete(PasswordResetToken).where(PasswordResetToken.user_id == user.id)
        )
        token, token_hash = _new_token()
        ttl = timedelta(minutes=get_settings().password_reset_ttl_minutes)
        self._session.add(
            PasswordResetToken(user_id=user.id, token_hash=token_hash, expires_at=now + ttl)
        )
        return token

    def reset_password(self, data: PasswordResetConfirm) -> None:
        """Set the password and log out every device. Raise InvalidLinkError."""
        # Deleting and reading in one statement means a token cannot be used twice.
        user_id = self._session.scalar(
            delete(PasswordResetToken)
            .where(
                PasswordResetToken.token_hash == _hash_token(data.token),
                PasswordResetToken.expires_at > utcnow(),
            )
            .returning(PasswordResetToken.user_id)
        )
        user = self._session.get(User, user_id) if user_id else None
        if user is None:
            raise InvalidLinkError("This reset link is invalid or has expired")
        user.password_hash = _hasher.hash(data.new_password)
        self._session.execute(delete(AuthSession).where(AuthSession.user_id == user.id))

    def update_user(self, user_id: UUID, data: UserUpdate) -> UserRead:
        user = self._session.get(User, user_id)
        if user is None:
            raise NotFoundError("User not found")
        user.target_accent = data.target_accent
        return UserRead.model_validate(user)

    def resolve_session(self, token: str) -> UserRead | None:
        user = self._session.scalar(
            select(User)
            .join(AuthSession, AuthSession.user_id == User.id)
            .where(AuthSession.token_hash == _hash_token(token), AuthSession.expires_at > utcnow())
        )
        return UserRead.model_validate(user) if user else None

    def _find(self, email: str) -> User | None:
        return self._session.scalar(select(User).where(User.email == email))

    def _start_session(self, user_id: UUID) -> str:
        now = utcnow()
        self._session.execute(
            delete(AuthSession).where(AuthSession.user_id == user_id, AuthSession.expires_at <= now)
        )
        token, token_hash = _new_token()
        ttl = timedelta(days=get_settings().session_ttl_days)
        self._session.add(AuthSession(user_id=user_id, token_hash=token_hash, expires_at=now + ttl))
        return token
