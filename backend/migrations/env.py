from typing import Any

from alembic import context

from app.core.db import UtcDateTime, get_engine
from app.models import metadata


def render_item(kind: str, item: Any, _: Any) -> str | bool:
    # Keep migrations independent of application code, which may change later.
    if kind == "type" and isinstance(item, UtcDateTime):
        return "sa.DateTime(timezone=True)"
    return False


with get_engine().connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=metadata,
        render_item=render_item,
        render_as_batch=True,  # SQLite cannot ALTER most things in place
    )
    with context.begin_transaction():
        context.run_migrations()
