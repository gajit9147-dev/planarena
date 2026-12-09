"""Deterministic offline planner used when Gemini is unavailable.

Keeps the app fully functional for demos and testing. The output
schema matches the live agent loop exactly, so the UI cannot tell the
difference apart from the "mode" flag on the response.
"""
from __future__ import annotations

from validation import EventInput

# Budget split presets per event family. Percentages must total 100.
_BUDGET_SPLITS: dict[str, list[tuple[str, int]]] = {
    "shaadi": [
        ("Venue & decor", 35),
        ("Catering", 30),
        ("Outfits & jewellery", 12),
        ("Photo & video", 8),
        ("Music & entertainment", 6),
        ("Invitations & gifts", 4),
        ("Contingency", 5),
    ],
    "fest": [
        ("Venue & stage", 25),
        ("Artist, sound & lights", 30),
        ("Food stalls", 15),
        ("Marketing", 10),
        ("Logistics & security", 10),
        ("Prizes", 5),
        ("Contingency", 5),
    ],
    "birthday": [
        ("Venue & decor", 25),
        ("Cake & catering", 35),
        ("Games & entertainment", 15),
        ("Return gifts", 10),
        ("Photography", 8),
        ("Contingency", 7),
    ],
    "default": [
        ("Venue", 30),
        ("Catering", 30),
        ("Program & speakers", 15),
        ("Logistics", 10),
        ("Marketing & invites", 10),
        ("Contingency", 5),
    ],
}

_SCHEDULES: dict[str, list[tuple[str, str]]] = {
    "shaadi": [
        ("09:00", "Venue setup, mandap and decor check"),
        ("11:00", "Baraat assembly and welcome drinks"),
        ("12:30", "Main ceremony begins"),
        ("14:00", "Lunch service opens in waves"),
        ("16:00", "Photo session and family meets"),
        ("18:30", "Evening reception, music and dinner"),
        ("21:30", "Vidaai and vendor load-out"),
    ],
    "fest": [
        ("08:00", "Crew call, stage sound-check and stall setup"),
        ("10:00", "Gates open, registration desk live"),
        ("10:30", "Opening act and host welcome"),
        ("12:30", "Competition slots and food stall rush"),
        ("15:00", "Headliner sound-check, crowd games"),
        ("17:00", "Headline performance"),
        ("19:00", "Prize distribution and closing notes"),
    ],
    "birthday": [
        ("15:00", "Decor, balloons and cake table setup"),
        ("17:00", "Guests arrive, welcome games begin"),
        ("17:45", "Group games and activities"),
        ("18:30", "Cake cutting and photos"),
        ("19:00", "Snacks and dinner service"),
        ("20:00", "Return gifts and wind-down"),
    ],
    "default": [
        ("09:00", "Venue setup and vendor check-in"),
        ("10:30", "Guest arrival and registration"),
        ("11:00", "Opening session"),
        ("13:00", "Lunch and networking"),
        ("14:30", "Main program continues"),
        ("17:00", "Closing remarks and feedback"),
    ],
}

_CHECKLIST: list[tuple[str, int, str]] = [
    # (item, days before event, priority)
    ("Lock the venue and pay the booking advance", 30, "high"),
    ("Shortlist caterers and schedule a tasting", 25, "high"),
    ("Send invitations and open RSVP tracking", 21, "high"),
    ("Book photographer, music and key vendors", 18, "high"),
    ("Arrange seating, parking and signage plan", 10, "medium"),
    ("Confirm final guest count with the caterer", 5, "high"),
    ("Prepare an emergency kit and contact sheet", 3, "medium"),
    ("Full venue walkthrough and vendor reconfirmation", 1, "high"),
]

_FAMILIES = {
    "shaadi": ("shaadi", "wedding", "marriage", "vivah", "shadi"),
    "fest": ("fest", "festival", "concert", "college fest", "cultural"),
    "birthday": ("birthday", "janamdin", "party"),
}


def _family_for(event_type: str) -> str:
    """Map a free-text event type onto the closest preset family."""
    lowered = event_type.lower()
    for family, keywords in _FAMILIES.items():
        if any(keyword in lowered for keyword in keywords):
            return family
    return "default"


def _budget_rows(family: str, budget_inr: int) -> list[dict]:
    """Turn percentage splits into rupee rows that sum to the budget."""
    rows = []
    allocated = 0
    splits = _BUDGET_SPLITS[family]
    for index, (category, percent) in enumerate(splits):
        if index == len(splits) - 1:
            amount = budget_inr - allocated  # remainder kills rounding drift
        else:
            amount = round(budget_inr * percent / 100)
            allocated += amount
        rows.append(
            {
                "category": category,
                "amount_inr": amount,
                "percent": percent,
                "rationale": f"Standard {percent}% allocation for this kind of event.",
            }
        )
    return rows


def _schedule_rows(family: str, guests: int) -> list[dict]:
    """Build the day-of schedule, scaling staffing notes to headcount."""
    helpers = max(2, guests // 50)
    rows = []
    for time, activity in _SCHEDULES[family]:
        note = ""
        if "setup" in activity.lower():
            note = f"Keep about {helpers} helpers assigned here."
        elif "dinner" in activity.lower() or "lunch" in activity.lower():
            note = f"Plan serving for {guests} guests in waves."
        rows.append({"time": time, "activity": activity, "owner": "Event lead", "notes": note})
    return rows


def _checklist_rows(event: EventInput) -> list[dict]:
    """Anchor checklist deadlines to the event date."""
    rows = []
    for item, days_before, priority in _CHECKLIST:
        due = event.event_date.fromordinal(event.event_date.toordinal() - days_before)
        rows.append(
            {"item": item, "due_date": due.isoformat(), "priority": priority, "done": False}
        )
    return rows


def build_fallback_plan(event: EventInput) -> dict:
    """Produce a complete plan without any external AI call."""
    family = _family_for(event.event_type)
    plan = {
        "summary": (
            f"A practical {event.event_type} plan for {event.guests} guests "
            f"on {event.event_date.isoformat()} within a budget of "
            f"INR {event.budget_inr:,}."
        ),
        "schedule": _schedule_rows(family, event.guests),
        "budget": _budget_rows(family, event.budget_inr),
        "checklist": _checklist_rows(event),
    }
    # The offline mode still speaks through the three agents so the
    # debate view stays meaningful when the live model is unreachable.
    rounds = [
        {
            "round": 1,
            "mastermind": {
                "roles": ["Event lead", "Hospitality", "Logistics", "Vendors"],
                "tasks": [row["item"] for row in plan["checklist"][:4]],
            },
            "workhorse_summary": plan["summary"],
            "advocate": {
                "verdict": "APPROVE",
                "issues": [],
                "fixes": [],
                "comment": "Offline reference plan; rerun with live AI for a tailored debate.",
            },
            "verdict": "APPROVE",
        }
    ]
    return {
        "event": {
            "event_type": event.event_type,
            "event_date": event.event_date.isoformat(),
            "budget_inr": event.budget_inr,
            "guests": event.guests,
            "language": event.language,
        },
        "rounds": rounds,
        "plan": plan,
    }
