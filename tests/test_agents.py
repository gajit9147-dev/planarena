"""Agent-loop tests with a scripted fake Gemini client."""
from datetime import date, timedelta

from agents import MAX_ROUNDS, run_agent_loop
from gemini_client import GeminiError
from validation import parse_event_input


def make_event():
    return parse_event_input(
        {
            "event_type": "College Fest",
            "event_date": (date.today() + timedelta(days=20)).isoformat(),
            "budget": "80000",
            "guests": "250",
            "language": "en",
        }
    )


class FakeClient:
    """Answers like Gemini would, with a scripted verdict sequence."""

    def __init__(self, verdicts):
        self.verdicts = list(verdicts)
        self.calls = []

    def generate_json(self, system_prompt, user_prompt):
        self.calls.append(user_prompt)
        if "MASTERMIND" in system_prompt:
            return {"roles": ["Lead"], "workstreams": [{"role": "Lead", "task": "All", "why": "Solo"}], "watchpoints": ["Rain"]}
        if "WORKHORSE" in system_prompt:
            return {
                "summary": "A plan.",
                "schedule": [{"time": "10:00", "activity": "Open", "owner": "Lead", "notes": ""}],
                "budget": [{"category": "All", "amount_inr": 80000, "percent": 100, "rationale": "x"}],
                "checklist": [{"item": "Book venue", "due_date": "2026-12-20", "priority": "high"}],
            }
        # Devil's Advocate
        verdict = self.verdicts.pop(0) if self.verdicts else "APPROVE"
        return {"verdict": verdict, "issues": ["No rain plan"], "fixes": ["Add tent"], "comment": "Hmm."}


def test_loop_stops_on_first_approve():
    client = FakeClient(["APPROVE"])
    result = run_agent_loop(make_event(), client)
    assert len(result["rounds"]) == 1
    assert result["rounds"][0]["verdict"] == "APPROVE"
    assert result["plan"]["summary"] == "A plan."


def test_revise_triggers_second_round_with_critique():
    client = FakeClient(["REVISE", "APPROVE"])
    result = run_agent_loop(make_event(), client)
    assert len(result["rounds"]) == 2
    # The second Mastermind call must carry the critique forward.
    mastermind_calls = [c for c in client.calls if "Devil's Advocate sent" in c]
    assert len(mastermind_calls) == 1
    assert "No rain plan" in mastermind_calls[0]


def test_loop_caps_at_max_rounds():
    client = FakeClient(["REVISE"] * 10)
    result = run_agent_loop(make_event(), client)
    assert len(result["rounds"]) == MAX_ROUNDS


def test_event_echoed_in_result():
    result = run_agent_loop(make_event(), FakeClient([]))
    assert result["event"]["event_type"] == "College Fest"
    assert result["event"]["budget_inr"] == 80000


def test_round2_failure_keeps_round1_plan():
    class FailingRound2Client(FakeClient):
        def generate_json(self, system_prompt, user_prompt):
            if "DEVIL" in system_prompt and len(self.calls) >= 5:
                raise GeminiError("rate limited")
            result = super().generate_json(system_prompt, user_prompt)
            if "WORKHORSE" in system_prompt:
                result["summary"] = f"Plan #{len(self.calls)}"
            return result

    result = run_agent_loop(make_event(), FailingRound2Client(["REVISE"]))
    assert len(result["rounds"]) == 1
    assert result["plan"]["summary"] == result["rounds"][0]["workhorse_summary"]
