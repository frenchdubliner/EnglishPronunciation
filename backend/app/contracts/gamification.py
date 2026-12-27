from datetime import date

from pydantic import Field

from app.contracts.common import Schema


class XpAward(Schema):
    xp: int = Field(ge=0)
    new_level: int | None = Field(description="The level reached, if this award was a level-up")


class ProgressRead(Schema):
    level: int = Field(ge=1)
    xp_total: int = Field(ge=0)
    xp_into_level: int = Field(ge=0)
    xp_for_next_level: int = Field(gt=0, description="Size of the current level in XP")
    streak_days: int = Field(ge=0)
    last_active_on: date | None = Field(description="UTC date")


class DayActivity(Schema):
    day: date = Field(description="UTC date")
    attempts: int = Field(ge=0, description="Graded recordings")
    xp: int = Field(ge=0)
