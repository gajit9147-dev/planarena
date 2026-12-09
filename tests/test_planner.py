"""Offline planner tests: schema shape and budget integrity."""
from datetime import date, timedelta

from planner import build_fallback_plan
from validation import parse_event_input


def make_event(event_type="Shaadi", budget=200000, guests=400):
    return parse_event_input(
        {
            "event_type": event_type,
            "event_date": (date.today() + timedelta(days=45)).isoformat(),
            "budget": str(budget),
            "guests": str(guests),
            "language": "en",
        }
    )


def test_budget_rows_sum_to_total():
    event = make_event(budget=199999)  # odd number to catch rounding drift
    result = build_fallback_plan(event)
    total = sum(row["amount_inr"] for row in result["plan"]["budget"])
    assert total == 199999


def test_plan_has_all_sections():
    result = build_fallback_plan(make_event())
    plan = result["plan"]
    assert plan["summary"]
    assert len(plan["schedule"]) >= 5
    assert len(plan["budget"]) >= 5
    assert len(plan["checklist"]) >= 8


def test_checklist_due_dates_before_event():
    event = make_event()
    result = build_fallback_plan(event)
    for row in result["plan"]["checklist"]:
        assert row["due_date"] < event.event_date.isoformat()


def test_family_detection_changes_split():
    shaadi = build_fallback_plan(make_event(event_type="Shaadi"))["plan"]["budget"]
    birthday = build_fallback_plan(make_event(event_type="Birthday Party"))["plan"]["budget"]
    assert [r["category"] for r in shaadi] != [r["category"] for r in birthday]


def test_unknown_event_uses_default_family():
    result = build_fallback_plan(make_event(event_type="Book club meetup"))
    assert result["plan"]["budget"]  # still a full plan


def test_rounds_present_for_debate_view():
    result = build_fallback_plan(make_event())
    assert result["rounds"][0]["verdict"] == "APPROVE"


def test_all_budget_presets_sum_to_100_percent():
    from planner import _BUDGET_SPLITS

    for family, splits in _BUDGET_SPLITS.items():
        assert sum(pct for _, pct in splits) == 100, family
