import re
from datetime import timedelta

import pytest
from sqlalchemy import update

from app.core.db import new_session, utcnow
from app.modules.auth.models import AuthSession, PasswordResetToken, PendingRegistration
from app.modules.auth.service import EMAIL_COOLDOWN

AUTH = "/api/v1/auth"
ANA = {"email": "ana@example.com", "password": "first-password"}


@pytest.fixture
def outbox(monkeypatch) -> list[tuple[str, str, str]]:
    sent: list[tuple[str, str, str]] = []
    monkeypatch.setattr("app.modules.auth.router.send_mail", lambda *mail: sent.append(mail))
    return sent


@pytest.fixture
def ana(client, outbox):
    """Registered, verified and logged in."""
    register(client)
    assert confirm_registration(client, token_from(outbox.pop())).status_code == 201
    return client


def register(client, **changes) -> None:
    body = ANA | {"target_accent": "en-US-GA"} | changes
    response = client.post(f"{AUTH}/register", json=body)
    assert (response.status_code, response.content) == (202, b"null")
    assert "set-cookie" not in response.headers


def confirm_registration(client, token: str, password: str = ANA["password"]):
    return client.post(f"{AUTH}/register/confirm", json={"token": token, "password": password})


def login(client, password: str, email: str = ANA["email"]) -> int:
    return client.post(f"{AUTH}/login", json={"email": email, "password": password}).status_code


def request_reset(client, email: str = ANA["email"]) -> None:
    assert client.post(f"{AUTH}/password-reset", json={"email": email}).status_code == 202


def confirm(client, token: str, password: str = "second-password"):
    return client.post(
        f"{AUTH}/password-reset/confirm", json={"token": token, "new_password": password}
    )


def token_from(mail: tuple[str, str, str]) -> str:
    match = re.search(r"http://localhost:3000/[a-z-]+#token=(\S+)", mail[2])
    assert match
    return match[1]


def age(model, **values) -> None:
    with new_session() as session, session.begin():
        session.execute(update(model).values(**values))


def test_register_login_logout(ana) -> None:
    assert ana.get(f"{AUTH}/me").json()["email"] == ANA["email"]
    assert ana.post(f"{AUTH}/logout").status_code == 204
    assert ana.get(f"{AUTH}/me").status_code == 401
    assert login(ana, ANA["password"], "ANA@Example.com") == 200
    assert ana.get(f"{AUTH}/me").status_code == 200


def test_logout_revokes_the_token_itself(ana) -> None:
    token = ana.cookies["session"]
    ana.post(f"{AUTH}/logout")
    assert ana.get(f"{AUTH}/me", headers={"cookie": f"session={token}"}).status_code == 401


def test_bad_logins(ana) -> None:
    assert login(ana, "wrong-password") == 401
    assert login(ana, ANA["password"], "nobody@example.com") == 401


def test_no_access_before_verification(client, outbox) -> None:
    register(client)
    assert client.get(f"{AUTH}/me").status_code == 401
    assert login(client, ANA["password"]) == 401
    request_reset(client)
    assert len(outbox) == 1, "an unverified email must not get a reset link"

    token = token_from(outbox[0])
    assert confirm_registration(client, token).status_code == 201
    assert client.get(f"{AUTH}/me").status_code == 200
    assert confirm_registration(client, token).json()["code"] == "invalid_link"


def test_verification_needs_the_registration_password(client, outbox) -> None:
    register(client)
    token = token_from(outbox[0])
    assert confirm_registration(client, token, "a-wrong-guess").status_code == 401
    assert login(client, ANA["password"]) == 401
    assert confirm_registration(client, token).status_code == 201


def test_expired_verification_link(client, outbox) -> None:
    register(client)
    age(PendingRegistration, expires_at=utcnow())
    assert confirm_registration(client, token_from(outbox[0])).status_code == 400


def test_registering_an_existing_email_changes_nothing(ana, outbox) -> None:
    register(ana, email="Ana@example.com", password="attacker-password")
    assert outbox[0][:2] == (ANA["email"], "You already have an account")
    assert "token" not in outbox[0][2]
    assert login(ana, "attacker-password") == 401
    assert login(ana, ANA["password"]) == 200


def test_registration_cooldown_and_competing_links(client, outbox) -> None:
    register(client, password="someone-elses-password")
    register(client)
    assert len(outbox) == 1
    age(PendingRegistration, created_at=utcnow() - EMAIL_COOLDOWN - timedelta(seconds=1))
    register(client)
    assert confirm_registration(client, token_from(outbox[1])).status_code == 201
    first = confirm_registration(client, token_from(outbox[0]), "someone-elses-password")
    assert first.status_code == 400


def test_expired_session(ana) -> None:
    age(AuthSession, expires_at=utcnow())
    assert ana.get(f"{AUTH}/me").status_code == 401


def test_update_accent(ana) -> None:
    ana.patch(f"{AUTH}/me", json={"target_accent": "en-GB-RP"})
    assert ana.get(f"{AUTH}/me").json()["target_accent"] == "en-GB-RP"


def test_password_reset(ana, outbox) -> None:
    request_reset(ana)
    assert outbox[0][0] == ANA["email"]
    token = token_from(outbox[0])
    assert confirm(ana, token).status_code == 204
    assert ana.get(f"{AUTH}/me").status_code == 401, "existing sessions must end"
    assert login(ana, ANA["password"]) == 401
    assert login(ana, "second-password") == 200
    assert confirm(ana, token, "third-password").json()["code"] == "invalid_link"


def test_expired_reset_token(ana, outbox) -> None:
    request_reset(ana)
    age(PasswordResetToken, expires_at=utcnow())
    assert confirm(ana, token_from(outbox[0])).status_code == 400
    assert login(ana, ANA["password"]) == 200


def test_unknown_email_sends_nothing(client, outbox) -> None:
    request_reset(client, "nobody@example.com")
    assert outbox == []


def test_reset_cooldown(ana, outbox) -> None:
    request_reset(ana)
    request_reset(ana)
    assert len(outbox) == 1
    age(PasswordResetToken, created_at=utcnow() - EMAIL_COOLDOWN - timedelta(seconds=1))
    request_reset(ana)
    assert len(outbox) == 2
    assert confirm(ana, token_from(outbox[0])).status_code == 400, "only the newest link works"
    assert confirm(ana, token_from(outbox[1])).status_code == 204
