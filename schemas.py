from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

LeadIntent = Literal["quote", "schedule", "emergency"]


class LeadSubmission(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(..., min_length=1, max_length=80, examples=["Jordan"])
    phone: str = Field(..., min_length=7, max_length=32, examples=["+15551234567"])
    message: str = Field(..., min_length=2, max_length=500, examples=["leaky pipe"])
    email: str | None = Field(default=None, max_length=120)
    source: str = Field(default="website", max_length=60)

    @field_validator("phone")
    @classmethod
    def phone_has_digits(cls, value: str) -> str:
        digits = [char for char in value if char.isdigit()]
        if len(digits) < 7:
            raise ValueError("phone must include at least seven digits")
        return value


class DispatchResponse(BaseModel):
    lead_id: str
    room: str
    token: str
    url: str
    playground_url: str
    agent_name: str
    submitted_at: str
    sip: dict[str, str | bool | None]


def new_lead_id() -> str:
    return f"lead_{uuid4().hex[:12]}"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
