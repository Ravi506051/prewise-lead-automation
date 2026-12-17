from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{(ROOT / 'data' / 'leads.sqlite3').as_posix()}")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY") or None
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    booking_url: str | None = os.getenv("BOOKING_URL") or None
    owner_name: str = os.getenv("OWNER_NAME", "Prewise Sales")
    max_automated_messages: int = max(0, int(os.getenv("MAX_AUTOMATED_MESSAGES", "2")))
    followup_consent_required: bool = os.getenv("FOLLOWUP_CONSENT_REQUIRED", "true").lower() == "true"


settings = Settings()

