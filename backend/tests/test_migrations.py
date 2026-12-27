from pathlib import Path

from alembic import command
from alembic.config import Config

from app.core.config import get_settings
from app.core.db import get_engine

BACKEND = Path(__file__).resolve().parents[1]


def test_migrations_match_the_models(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("APP_DATABASE_URL", f"sqlite:///{tmp_path}/migrated.db")
    get_settings.cache_clear()
    get_engine.cache_clear()
    config = Config(BACKEND / "alembic.ini")
    command.upgrade(config, "head")
    command.check(config)  # fails if a model change has no migration
    command.downgrade(config, "base")
