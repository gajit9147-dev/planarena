"""Validation unit tests: good input parses, bad input is rejected."""
from datetime import date, timedelta

import pytest

from validation import ValidationError, parse_event_input


def future(days=30):
    return (date.today() + timedelta(days=days)).isoformat()


def valid_payload(**overrides):
    payload = {
        "event_type": "College Fest",
        "event_date": future(),
        "budget": "150000",
        "guests": "300",
        "language": "en",
    }
    payload.update(overrides)
    return payload


def test_valid_payload_parses():
    event = parse_event_input(valid_payload())
    assert event.event_type == "College Fest"
    assert event.budget_inr == 150000
    assert event.guests == 300
    assert event.language == "en"


def test_budget_with_commas_parses():
    event = parse_event_input(valid_payload(budget="1,50,000"))
    assert event.budget_inr == 150000


def test_hindi_language_detected():
    event = parse_event_input(valid_payload(language="hindi"))
    assert event.language == "hi"


def test_missing_event_type_rejected():
    with pytest.raises(ValidationError) as exc:
        parse_event_input(valid_payload(event_type=""))
    assert exc.value.field == "event_type"


def test_markup_is_stripped_from_event_type():
    event = parse_event_input(valid_payload(event_type="<script>Fest</script>"))
    assert "<" not in event.event_type
    assert "Fest" in event.event_type


def test_past_date_rejected():
    past = (date.today() - timedelta(days=1)).isoformat()
    with pytest.raises(ValidationError) as exc:
        parse_event_input(valid_payload(event_date=past))
    assert exc.value.field == "event_date"


def test_bad_date_format_rejected():
    with pytest.raises(ValidationError):
        parse_event_input(valid_payload(event_date="31-12-2026"))


def test_tiny_budget_rejected():
    with pytest.raises(ValidationError) as exc:
        parse_event_input(valid_payload(budget="10"))
    assert exc.value.field == "budget"


def test_non_numeric_guests_rejected():
    with pytest.raises(ValidationError) as exc:
        parse_event_input(valid_payload(guests="many"))
    assert exc.value.field == "guests"


def test_oversized_event_type_rejected():
    with pytest.raises(ValidationError):
        parse_event_input(valid_payload(event_type="x" * 61))


def test_non_dict_payload_rejected():
    with pytest.raises(ValidationError):
        parse_event_input(["not", "a", "dict"])


def test_boolean_budget_rejected():
    with pytest.raises(ValidationError) as exc:
        parse_event_input(valid_payload(budget=True))
    assert exc.value.field == "budget"
