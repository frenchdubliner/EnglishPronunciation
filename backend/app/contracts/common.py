from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

Score = Annotated[float, Field(ge=0, le=100, description="0 (worst) to 100 (best)")]


class Schema(BaseModel):
    """Base for all DTOs. `from_attributes` lets services validate ORM rows directly."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class Accent(StrEnum):
    EN_GB_RP = "en-GB-RP"
    EN_US_GA = "en-US-GA"


class ErrorResponse(Schema):
    code: str = Field(examples=["not_found"])
    message: str


class HealthRead(Schema):
    status: str = "ok"
