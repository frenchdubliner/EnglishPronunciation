import re
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi import BackgroundTasks, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.db import SessionDep, new_session
from app.modules.auth.models import AuthSession, User
from scripts.export_openapi import TARGET, render


def test_exported_contract_is_current() -> None:
    assert TARGET.read_text(encoding="utf-8") == render(), (
        "Contract changed: run `make contract` from the repository root"
    )


def test_health(client) -> None:
    assert client.get("/api/v1/health").json() == {"status": "ok"}


def test_protected_route_requires_login(client) -> None:
    response = client.get("/api/v1/progress")
    assert response.status_code == 401
    assert response.json()["code"] == "not_authenticated"


PUBLIC = {
    "get_health",
    "register",
    "confirm_registration",
    "login",
    "logout",
    "request_password_reset",
    "confirm_password_reset",
}


def test_every_other_route_requires_login(client) -> None:
    """Add to PUBLIC only what someone without a verified account may use."""
    checked = 0
    for path, operations in client.app.openapi()["paths"].items():
        for method, operation in operations.items():
            if operation["operationId"] in PUBLIC:
                continue
            url = re.sub(r"\{\w+\}", str(uuid4()), path)
            assert client.request(method, url).status_code == 401, f"{method} {path}"
            checked += 1
    assert checked >= 11


def test_oversized_recording_is_rejected(user_client) -> None:
    response = user_client.post(
        "/api/v1/attempts",
        data={"exercise_id": str(uuid4())},
        files={"audio": ("a.wav", b"0" * 2_000_001, "audio/wav")},
    )
    assert response.status_code == 413


def test_background_task_sees_committed_rows() -> None:
    """practice.create_attempt relies on the commit happening before its background task."""
    app = FastAPI()
    seen: list[str] = []

    def read_back() -> None:
        with new_session() as session:
            seen.extend(session.scalars(select(User.email)))

    @app.post("/")
    def create(session: SessionDep, background: BackgroundTasks) -> None:
        session.add(User(email="ana@example.com", password_hash="x", target_accent="en-GB-RP"))
        background.add_task(read_back)

    TestClient(app).post("/")
    assert seen == ["ana@example.com"]


def test_datetimes_stay_utc_aware(user) -> None:
    expires = datetime(2030, 1, 1, tzinfo=UTC)
    with new_session() as session, session.begin():
        session.add(AuthSession(user_id=user.id, token_hash="h", expires_at=expires))
    with new_session() as session:
        assert session.scalars(select(AuthSession.expires_at)).one() == expires


def test_foreign_keys_are_enforced() -> None:
    with pytest.raises(IntegrityError), new_session() as session, session.begin():
        session.add(AuthSession(user_id=uuid4(), token_hash="h", expires_at=datetime.now(UTC)))
