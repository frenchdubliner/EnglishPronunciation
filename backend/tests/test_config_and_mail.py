import pytest
from pydantic import ValidationError

from app.core import mail
from app.core.config import Settings, get_settings

SMTP = {"smtp_username": "me@gmail.com", "smtp_password": "app-password"}


def test_production_requires_https_and_smtp() -> None:
    with pytest.raises(ValidationError, match="https"):
        Settings(environment="production", public_url="http://example.com", **SMTP)
    with pytest.raises(ValidationError, match="SMTP"):
        Settings(environment="production", public_url="https://example.com")
    settings = Settings(environment="production", public_url="https://example.com/", **SMTP)
    assert settings.cookie_secure and settings.public_url == "https://example.com"


class FakeSmtp:
    calls: list = []

    def __init__(self, host, port, timeout) -> None:
        self.calls.append(("connect", host, port))

    def __enter__(self):
        return self

    def __exit__(self, *_) -> None: ...

    def starttls(self, context) -> None:
        self.calls.append(("starttls", context.check_hostname))

    def login(self, username, password) -> None:
        self.calls.append(("login", username, password))

    def send_message(self, message) -> None:
        self.calls.append(("send", message["From"], message["To"]))


def test_gmail_uses_starttls_before_login(monkeypatch) -> None:
    monkeypatch.setenv("APP_SMTP_USERNAME", SMTP["smtp_username"])
    monkeypatch.setenv("APP_SMTP_PASSWORD", SMTP["smtp_password"])
    get_settings.cache_clear()
    monkeypatch.setattr(FakeSmtp, "calls", [])
    monkeypatch.setattr(mail.smtplib, "SMTP", FakeSmtp)
    mail.send_mail("ana@example.com", "Hi", "Body")
    assert FakeSmtp.calls == [
        ("connect", "smtp.gmail.com", 587),
        ("starttls", True),
        ("login", "me@gmail.com", "app-password"),
        ("send", "me@gmail.com", "ana@example.com"),
    ]
