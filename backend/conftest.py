import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from app.contracts.auth import UserRead
from app.contracts.common import Accent
from app.core.config import Settings, get_settings
from app.core.db import get_engine, new_session
from app.main import create_app
from app.models import metadata
from app.modules.auth.models import User
from app.wiring import get_current_user


@pytest.fixture(autouse=True)
def engine(tmp_path, monkeypatch) -> Iterator[Engine]:
    """A fresh SQLite file per test; nothing touches the development database."""
    # Ignore the developer's .env and shell, so tests can never send real email.
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for name in [n for n in os.environ if n.startswith("APP_")]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("APP_DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("APP_MEDIA_DIR", str(tmp_path / "media"))
    get_settings.cache_clear()
    get_engine.cache_clear()
    engine = get_engine()
    metadata.create_all(engine)
    yield engine
    engine.dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()


@pytest.fixture
def user() -> UserRead:
    with new_session() as session, session.begin():
        row = User(email="learner@example.com", password_hash="x", target_accent=Accent.EN_GB_RP)
        session.add(row)
        session.flush()
        return UserRead.model_validate(row)


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app()) as client:
        yield client


@pytest.fixture
def user_client(client: TestClient, user: UserRead) -> TestClient:
    """Logged in as `user` without going through the auth module."""
    client.app.dependency_overrides[get_current_user] = lambda: user
    return client
