"""Email texts. Each function returns (subject, body).

Tokens go in the URL fragment, which browsers never send, so they stay out of access logs.
"""

from app.core.config import get_settings


def verify_email(token: str) -> tuple[str, str]:
    settings = get_settings()
    return (
        "Confirm your email",
        "Open this link and enter your password to finish creating your account:\n\n"
        f"{settings.public_url}/verify-email#token={token}\n\n"
        f"It expires in {settings.registration_ttl_hours} hours. "
        "If you did not sign up, ignore this email and no account will be created.\n",
    )


def account_exists() -> tuple[str, str]:
    url = get_settings().public_url
    return (
        "You already have an account",
        "Someone tried to sign up with this email, but it already has an account.\n\n"
        f"Log in: {url}/login\nForgot your password? {url}/forgot-password\n\n"
        "If this was not you, ignore this email. Nothing has changed.\n",
    )


def reset_password(token: str) -> tuple[str, str]:
    settings = get_settings()
    return (
        "Reset your password",
        "Open this link to choose a new password:\n\n"
        f"{settings.public_url}/reset-password#token={token}\n\n"
        f"It works once and expires in {settings.password_reset_ttl_minutes} minutes. "
        "If you did not ask for this, ignore this email.\n",
    )
