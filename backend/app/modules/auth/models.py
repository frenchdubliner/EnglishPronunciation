from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, CreatedAtMixin, IdMixin


class PendingRegistration(IdMixin, CreatedAtMixin, Base):
    """A sign-up whose email is not verified yet. Becomes a User when the link is confirmed.

    Several may exist for one email, each with its own password and link.
    """

    __tablename__ = "pending_registrations"

    email: Mapped[str] = mapped_column(String(320), index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    target_accent: Mapped[str] = mapped_column(String(16))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime]


class User(IdMixin, CreatedAtMixin, Base):
    """Exists only once the email is verified, so every user row can be trusted."""

    __tablename__ = "users"

    # Lowercased by the contract.
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    target_accent: Mapped[str] = mapped_column(String(16))


class AuthSession(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "auth_sessions"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # SHA-256 of the cookie token; the token itself is never stored.
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime]


class PasswordResetToken(IdMixin, CreatedAtMixin, Base):
    """Deleted when used."""

    __tablename__ = "password_reset_tokens"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime]
