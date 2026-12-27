from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, EmailStr, Field

from app.contracts.common import Accent, Schema

# Lowercased, so one mailbox cannot register twice with different capitals.
Email = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[str, Field(min_length=10, max_length=128)]


class RegisterRequest(Schema):
    email: Email
    password: NewPassword
    target_accent: Accent


class RegistrationConfirm(Schema):
    token: str = Field(max_length=128, description="From the link in the email")
    password: str = Field(max_length=128, description="The password chosen at registration")


class LoginRequest(Schema):
    email: Email
    password: str = Field(max_length=128)


class PasswordResetRequest(Schema):
    email: Email


class PasswordResetConfirm(Schema):
    token: str = Field(max_length=128, description="From the link in the email")
    new_password: NewPassword


class UserUpdate(Schema):
    target_accent: Accent


class UserRead(Schema):
    id: UUID
    email: str
    target_accent: Accent
    created_at: datetime
