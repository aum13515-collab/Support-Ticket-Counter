import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_ticket_router.db")

from app.db import Base, engine
from app import llm_client
from app.main import app


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_create_ticket_and_fetch_it(client, monkeypatch):
    monkeypatch.setattr(
        "app.main.classify_ticket",
        lambda message: {
            "category": "billing",
            "sentiment": "angry",
            "is_abusive": False,
            "tags": ["billing", "urgent"],
            "suggested_reply": "We are sorry about this.",
        },
    )

    response = client.post(
        "/tickets",
        json={
            "customer_email": "customer@example.com",
            "customer_name": "Ada",
            "message": "The bill is wrong and I am furious",
            "is_enterprise": True,
            "previous_ticket_count": 3,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["priority"] == "High"
    assert payload["suggested_reply"] == "We are sorry about this."
    assert payload["category"] == "billing"

    ticket_id = payload["id"]
    get_response = client.get(f"/tickets/{ticket_id}")
    assert get_response.status_code == 200
    assert get_response.json()["customer_email"] == "customer@example.com"


def test_abusive_ticket_strips_suggested_reply(client, monkeypatch):
    monkeypatch.setattr(
        "app.main.classify_ticket",
        lambda message: {
            "category": "other",
            "sentiment": "neutral",
            "is_abusive": True,
            "tags": ["abuse"],
            "suggested_reply": "Please calm down.",
        },
    )

    response = client.post(
        "/tickets",
        json={
            "customer_email": "abusive@example.com",
            "message": "You people are useless",
        },
    )

    assert response.status_code == 200
    assert response.json()["suggested_reply"] is None


def test_feedback_endpoint_updates_ticket_without_reclassifying(client, monkeypatch):
    monkeypatch.setattr(
        "app.main.classify_ticket",
        lambda message: {
            "category": "delivery",
            "sentiment": "frustrated",
            "is_abusive": False,
            "tags": ["delivery"],
            "suggested_reply": "We will help.",
        },
    )

    create_response = client.post(
        "/tickets",
        json={
            "customer_email": "feedback@example.com",
            "message": "My package is late",
        },
    )
    ticket_id = create_response.json()["id"]

    feedback_response = client.post(
        f"/tickets/{ticket_id}/feedback",
        json={"is_correct": True, "note": "The routing looks right"},
    )

    assert feedback_response.status_code == 200
    assert feedback_response.json()["feedback"]["is_correct"] is True
    assert feedback_response.json()["feedback"]["note"] == "The routing looks right"


def test_fallback_classification_when_llm_key_missing(monkeypatch):
    import app.llm_client as llm_client

    monkeypatch.setattr(llm_client, "API_KEY", None)

    result = llm_client.classify_ticket("My refund is late")

    assert result["category"] == "refund"
    assert result["sentiment"] == "frustrated"
    assert result["is_abusive"] is False
    assert "refund" in result["tags"]
