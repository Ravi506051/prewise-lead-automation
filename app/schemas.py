from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class Source(StrEnum):
    INSTAGRAM = "instagram"
    WEBSITE = "website"
    REPLAY = "replay"


class LeadStatus(StrEnum):
    NEW = "new"
    QUALIFYING = "qualifying"
    QUALIFIED = "qualified"
    SCORED = "scored"
    FOLLOW_UP_QUEUED = "follow_up_queued"
    HANDED_OVER = "handed_over"
    PARKED = "parked"
    OPTED_OUT = "opted_out"
    CLOSED = "closed"
    ERROR = "error"


class ScoreLabel(StrEnum):
    HOT = "hot"
    WARM = "warm"
    COLD = "cold"


class LeadIn(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    source: Source
    external_id: str | None = Field(default=None, max_length=200)
    idempotency_key: str | None = Field(default=None, max_length=200)
    name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=40)
    handle: str | None = Field(default=None, max_length=120)
    message: str = Field(min_length=1, max_length=8000)
    company: str | None = Field(default=None, max_length=200)
    location: str | None = Field(default=None, max_length=200)
    consent_to_contact: bool = False
    received_at: datetime | None = None

    @field_validator("email")
    @classmethod
    def basic_email_validation(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip().lower()
        if "@" not in value or value.startswith("@") or value.endswith("@"):
            raise ValueError("email must be a valid address")
        return value

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        digits = "".join(c for c in value if c.isdigit())
        return ("+" + digits) if digits else None


class Qualification(BaseModel):
    need: str | None = Field(default=None, max_length=500)
    budget_amount: float | None = Field(default=None, ge=0)
    budget_currency: str | None = Field(default=None, max_length=8)
    budget_text: str | None = Field(default=None, max_length=100)
    timeline_days: int | None = Field(default=None, ge=0, le=3650)
    timeline_text: str | None = Field(default=None, max_length=100)
    decision_maker: bool | None = None
    company: str | None = Field(default=None, max_length=200)
    location: str | None = Field(default=None, max_length=200)
    missing_fields: list[str] = Field(default_factory=list)
    sensitive_case: str | None = None
    opt_out: bool = False
    confidence: float = Field(default=0.55, ge=0, le=1)
    evidence: dict[str, str] = Field(default_factory=dict)


class ScoreCard(BaseModel):
    label: ScoreLabel
    points: int = Field(ge=0, le=100)
    reason: str
    confidence: float = Field(ge=0, le=1)
    signals: dict[str, int]
    rubric_version: str


class IngestResult(BaseModel):
    lead_id: str
    status: LeadStatus
    duplicate: bool = False
    idempotent_replay: bool = False
    score: ScoreCard | None = None
    action: str


class ReplyIn(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    email: str | None = None
    phone: str | None = None


class LeadView(BaseModel):
    id: str
    sources: list[str]
    name: str | None
    email_masked: str | None
    phone_masked: str | None
    handle: str | None
    message_preview: str
    extracted: Qualification | None
    score: ScoreCard | None
    status: LeadStatus
    owner: str | None
    consent_to_contact: bool
    created_at: datetime
    updated_at: datetime
    history: list[dict[str, Any]] = Field(default_factory=list)

