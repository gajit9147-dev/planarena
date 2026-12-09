"""The three-agent planning loop: Mastermind -> Workhorse -> Devil's Advocate.

Mastermind breaks the event down and assigns the tasks. Workhorse
turns the breakdown into a concrete schedule, budget split and
checklist. Devil's Advocate audits the plan and either approves it or
sends it back with issues, which starts the next round. The loop runs
at most MAX_ROUNDS rounds; every round is kept so the UI can replay
the debate.
"""
from __future__ import annotations

from functools import lru_cache
import json
import logging
from pathlib import Path

from gemini_client import GeminiClient, GeminiError
from validation import EventInput

logger = logging.getLogger("planarena.agents")

MAX_ROUNDS = 2
_PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


@lru_cache(maxsize=8)
def load_prompt(name: str) -> str:
    """Read and cache an agent's system prompt from the prompts/ directory."""
    return (_PROMPTS_DIR / name).read_text(encoding="utf-8")


def _event_brief(event: EventInput) -> str:
    """Render the shared brief every agent receives."""
    language = "Hindi (Devanagari)" if event.language == "hi" else "English"
    return (
        f"Event type: {event.event_type}\n"
        f"Date: {event.event_date.isoformat()} ({event.event_date.strftime('%A')})\n"
        f"Total budget: INR {event.budget_inr:,}\n"
        f"Expected guests: {event.guests:,}\n"
        f"Reply language: {language}\n"
    )


def _parse_review_verdict(review: dict) -> str:
    """Normalize the advocate verdict to APPROVE or REVISE."""
    verdict = str(review.get("verdict", "APPROVE")).strip().upper()
    return "REVISE" if verdict == "REVISE" else "APPROVE"


def _run_single_round(
    client: GeminiClient,
    brief: str,
    prompts: tuple[str, str, str],
    critique_json: str,
) -> tuple[dict, dict, dict]:
    """Execute one Mastermind -> Workhorse -> Devil's Advocate pass."""
    mastermind_prompt, workhorse_prompt, advocate_prompt = prompts
    mastermind_input = brief
    if critique_json:
        mastermind_input += (
            "\nThe Devil's Advocate sent the last plan back. "
            f"Fix every one of these issues:\n{critique_json}"
        )
    breakdown = client.generate_json(mastermind_prompt, mastermind_input)

    workhorse_input = (
        brief
        + "\nTask breakdown from the Mastermind:\n"
        + json.dumps(breakdown, ensure_ascii=False)
    )
    plan = client.generate_json(workhorse_prompt, workhorse_input)

    advocate_input = (
        brief
        + "\nPlan to audit:\n"
        + json.dumps(plan, ensure_ascii=False)
    )
    review = client.generate_json(advocate_prompt, advocate_input)
    return breakdown, plan, review


def run_agent_loop(event: EventInput, client: GeminiClient) -> dict:
    """Run the debate and return the transcript plus the final plan."""
    prompts = (
        load_prompt("mastermind.md"),
        load_prompt("workhorse.md"),
        load_prompt("devils_advocate.md"),
    )
    brief = _event_brief(event)
    rounds: list[dict] = []
    critique_json = ""
    last_completed_plan: dict = {}

    for round_no in range(1, MAX_ROUNDS + 1):
        try:
            breakdown, plan, review = _run_single_round(
                client, brief, prompts, critique_json
            )
        except GeminiError:
            # Quota or network trouble mid-debate: if an earlier round
            # already completed, keep its plan instead of failing hard.
            if last_completed_plan:
                logger.warning("degrading to the round-%s plan", len(rounds))
                break
            raise
        verdict = _parse_review_verdict(review)
        last_completed_plan = plan

        rounds.append(
            {
                "round": round_no,
                "mastermind": breakdown,
                "workhorse_summary": plan.get("summary", ""),
                "advocate": review,
                "verdict": verdict,
            }
        )
        logger.info("round %s finished with verdict %s", round_no, verdict)

        if verdict != "REVISE":
            break
        critique_payload = {
            "issues": review.get("issues", []),
            "fixes": review.get("fixes", []),
        }
        critique_json = json.dumps(critique_payload, ensure_ascii=False)

    return {
        "event": event.to_dict(),
        "rounds": rounds,
        "plan": last_completed_plan,
    }
