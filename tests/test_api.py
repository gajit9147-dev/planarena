"""API tests: the endpoint validates input and degrades gracefully."""
from datetime import date, timedelta

import pytest

from app import app


@pytest.fixture()
def client(monkeypatch):
    # No key in tests: the app must serve the offline planner.
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    app.config.update(TESTING=True)
    return app.test_client()


def future(days=30):
    return (date.today() + timedelta(days=days)).isoformat()


def test_index_serves_ui(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"PlanArena" in response.data


def test_healthz(client):
    assert client.get("/healthz").get_json() == {"status": "ok"}


def test_plan_offline_mode_without_key(client):
    response = client.post(
        "/api/plan",
        json={
            "event_type": "Birthday Party",
            "event_date": future(),
            "budget": 25000,
            "guests": 60,
            "language": "en",
        },
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["mode"] == "offline"
    assert data["plan"]["schedule"]
    total = sum(row["amount_inr"] for row in data["plan"]["budget"])
    assert total == 25000


def test_plan_rejects_bad_input(client):
    response = client.post("/api/plan", json={"event_type": "", "event_date": future(), "budget": 10, "guests": 3})
    assert response.status_code == 400
    data = response.get_json()
    assert data["field"] in {"event_type", "budget", "guests"}


def test_plan_rejects_empty_body(client):
    assert client.post("/api/plan", json={}).status_code == 400
