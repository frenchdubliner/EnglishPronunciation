"""Load data/exercises.json into the database. Safe to repeat; runs at every deployment.

Run from backend/ after the migrations: python -m app.modules.content.seed

The file is the only source of exercises: any exercise that is not in it is deactivated.
"""

import json
from collections import Counter
from pathlib import Path
from uuid import UUID, uuid5

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.db import new_session
from app.modules.content.models import Exercise, Phoneme

DATA = Path(__file__).parent / "data" / "exercises.json"
NAMESPACE = UUID("6f1c1f0e-7a55-4c39-9f0b-0d6c3c1c5a11")  # never change: ids depend on it


def exercise_id(accent: str, kind: str, text: str) -> UUID:
    """The same on every server and after every edit of anything but these three."""
    return uuid5(NAMESPACE, f"{accent}|{kind}|{text}")


def seed(session: Session) -> int:
    """Return the number of active exercises."""
    content = json.loads(DATA.read_text("utf-8"))

    session.execute(delete(Phoneme))
    session.add_all(Phoneme(**row) for row in content["phonemes"])

    unused = {row.id: row for row in session.scalars(select(Exercise))}
    positions: Counter[tuple[str, int]] = Counter()
    for item in content["exercises"]:
        group = (item["accent"], item["level"])
        positions[group] += 1
        id_ = exercise_id(item["accent"], item["kind"], item["text"])
        row = unused.pop(id_, None)
        if row is None:
            row = Exercise(id=id_)
            session.add(row)
        for name, value in item.items():
            setattr(row, name, value)
        row.reference_audio_path = item.get("reference_audio_path")
        row.position = positions[group]
        row.active = True
    for row in unused.values():
        row.active = False
    session.flush()
    return len(content["exercises"])


if __name__ == "__main__":
    with new_session() as session, session.begin():
        count = seed(session)
    print(f"{count} exercises are ready")
