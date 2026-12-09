"""Server-side validation and normalization for event inputs.

Every value that crosses the API boundary is checked here before the
agent loop ever sees it. Errors carry the field name so the UI can
highlight the offending input.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta

MIN_BUDGET_INR = 1_000
MAX_BUDGET_INR = 100_000_000
MIN_GUESTS = 5
MAX_GUESTS = 100_000
MAX_EVENT_TYPE_LEN = 60
MAX_DAYS_AHEAD = 366 * 2

# Strip anything that is not a letter, digit, whitespace or common
# punctuation. Keeps Hindi words intact while blocking markup/script.
_UNSAFE_CHARS = re.compile(r"[^\w\s\-&',.()]", re.UNICODE)
_WHITESPACE = re.compile(r"\s+")


class ValidationError(Exception):
    """Input failed validation; safe to show the message to the user."""

    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field
        self.message = message


@dataclass(frozen=True)
class EventInput:
    """Normalized event details passed through the agent loop."""

    event_type: str
    event_date: date
    budget_inr: int
    guests: int
    language: str  # "en" or "hi"

    def to_dict(self) -> dict:
        """Serialize the normalized event for JSON responses."""
        return {
            "event_type": self.event_type,
            "event_date": self.event_date.isoformat(),
            "budget_inr": self.budget_inr,
            "guests": self.guests,
            "language": self.language,
        }


def _clean_event_type(raw: object) -> str:
    if not isinstance(raw, str):
        raise ValidationError("event_type", "Event type is required.")
    cleaned = _WHITESPACE.sub(" ", _UNSAFE_CHARS.sub("", raw)).strip()
    if not cleaned:
        raise ValidationError("event_type", "Event type is required.")
    if len(cleaned) > MAX_EVENT_TYPE_LEN:
        raise ValidationError(
            "event_type",
            f"Keep the event type under {MAX_EVENT_TYPE_LEN} characters.",
        )
    return cleaned


def _parse_date(raw: object) -> date:
    if not isinstance(raw, str):
        raise ValidationError("event_date", "Event date is required.")
    try:
        parsed = date.fromisoformat(raw.strip())
    except ValueError:
        raise ValidationError("event_date", "Use a valid date (YYYY-MM-DD).")
    today = date.today()
    if parsed < today:
        raise ValidationError("event_date", "The event date cannot be in the past.")
    if parsed > today + timedelta(days=MAX_DAYS_AHEAD):
        raise ValidationError("event_date", "Pick a date within the next two years.")
    return parsed


def _parse_int(raw: object, field: str, minimum: int, maximum: int, label: str) -> int:
    if isinstance(raw, bool):
        raise ValidationError(field, f"{label} must be a number.")
    try:
        value = int(str(raw).replace(",", "").strip())
    except (TypeError, ValueError):
        raise ValidationError(field, f"{label} must be a number.")
    if not minimum <= value <= maximum:
        raise ValidationError(
            field, f"{label} must be between {minimum:,} and {maximum:,}."
        )
    return value


def _parse_language(raw: object) -> str:
    cleaned = raw.strip().lower() if isinstance(raw, str) else ""
    return "hi" if cleaned in {"hi", "hindi"} else "en"


def parse_event_input(payload: object) -> EventInput:
    """Validate the raw JSON body and return a normalized EventInput."""
    if not isinstance(payload, dict):
        raise ValidationError("event_type", "Request body must be a JSON object.")
    return EventInput(
        event_type=_clean_event_type(payload.get("event_type")),
        event_date=_parse_date(payload.get("event_date")),
        budget_inr=_parse_int(
            payload.get("budget"), "budget", MIN_BUDGET_INR, MAX_BUDGET_INR, "Budget"
        ),
        guests=_parse_int(
            payload.get("guests"), "guests", MIN_GUESTS, MAX_GUESTS, "Guests"
        ),
        language=_parse_language(payload.get("language", "en")),
    )
