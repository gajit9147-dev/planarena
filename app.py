"""PlanArena - Event Manager AI.

Flask entrypoint. Serves the single-page UI and the /api/plan endpoint
that runs the three-agent planning loop (Mastermind, Workhorse and
Devil's Advocate) and returns the full debate transcript plus the
final event plan.
"""
from __future__ import annotations

from functools import lru_cache
import logging
import os

from flask import Flask, jsonify, render_template, request

from agents import run_agent_loop
from gemini_client import DEFAULT_MODEL, GeminiClient, GeminiError
from planner import build_fallback_plan
from validation import EventInput, ValidationError, parse_event_input

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("planarena")

app = Flask(__name__)

# Keep Hindi (Devanagari) text readable in JSON responses.
app.json.ensure_ascii = False


@lru_cache(maxsize=2)
def _cached_client(api_key: str, model: str) -> GeminiClient:
    """Reuse one GeminiClient (and its HTTP connection pool) per key/model."""
    return GeminiClient(api_key=api_key, model=model)


def make_gemini_client() -> GeminiClient | None:
    """Return a configured Gemini client, or None when no key is set."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        logger.warning("GEMINI_API_KEY not set; serving the offline planner")
        return None
    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    return _cached_client(api_key, model)


@app.get("/")
def index():
    """Serve the single-page arena UI."""
    return render_template("index.html")


@app.get("/healthz")
def healthz():
    """Liveness probe for the hosting platform."""
    return {"status": "ok"}


@app.post("/api/plan")
def plan():
    """Run the agent loop for one event and return transcript + plan."""
    try:
        event: EventInput = parse_event_input(request.get_json(silent=True) or {})
    except ValidationError as exc:
        return jsonify({"error": exc.message, "field": exc.field}), 400

    client = make_gemini_client()
    if client is not None:
        try:
            result = run_agent_loop(event, client)
            result["mode"] = "live"
            return jsonify(result)
        except GeminiError as exc:
            # A broken AI call must never break the demo; degrade gracefully.
            logger.error("Gemini failed, using offline planner: %s", exc)

    result = build_fallback_plan(event)
    result["mode"] = "offline"
    return jsonify(result)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="0.0.0.0", port=port, debug=False)
