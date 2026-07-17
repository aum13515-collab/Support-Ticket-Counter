"""FastAPI application entry point for the support ticket router.

The routes are intentionally straightforward so the core flow is easy to explain: validate input, classify once, compute priority in code, persist data, then expose list/get/feedback endpoints.
"""

from datetime import datetime, timezone
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.db import Base, SessionLocal, Ticket, engine
from app.llm_client import classify_ticket
from app.models import FeedbackCreate, FeedbackOut, TicketCreate, TicketOut
from app.rules import compute_priority

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Support Ticket Router")


def get_db():
    """Provide a database session for the request lifecycle."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ticket_to_out(ticket: Ticket) -> TicketOut:
    """Convert ORM data to a response model with the same shape used by the API."""
    return TicketOut(
        id=ticket.id,
        customer_email=ticket.customer_email,
        customer_name=ticket.customer_name,
        message=ticket.message,
        is_enterprise=ticket.is_enterprise,
        previous_ticket_count=ticket.previous_ticket_count,
        category=ticket.category,
        sentiment=ticket.sentiment,
        is_abusive=ticket.is_abusive,
        tags=ticket.tags or [],
        priority=ticket.priority,
        suggested_reply=ticket.suggested_reply,
        created_at=ticket.created_at,
        feedback=ticket.feedback,
    )


@app.post("/tickets", response_model=TicketOut)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)):
    """Create a ticket by classifying the message once and then applying deterministic business rules."""
    try:
        classification = classify_ticket(payload.message)
    except Exception as exc:  # pragma: no cover - exercised via runtime failure paths
        raise HTTPException(status_code=502, detail=f"LLM classification failed: {exc}") from exc

    # Determinism strategy: the priority is computed from structured fields in code, not from the raw LLM text, so repeated calls with the same input stay stable.
    priority = compute_priority(
        category=classification["category"],
        sentiment=classification["sentiment"],
        is_enterprise=payload.is_enterprise,
        previous_ticket_count=payload.previous_ticket_count,
    )

    suggested_reply = classification.get("suggested_reply")

    # RULE: abusive tickets always suppress the suggested reply regardless of the LLM output.
    if classification.get("is_abusive", False):
        suggested_reply = None

    ticket = Ticket(
        customer_email=payload.customer_email,
        customer_name=payload.customer_name,
        message=payload.message,
        is_enterprise=payload.is_enterprise,
        previous_ticket_count=payload.previous_ticket_count,
        category=classification["category"],
        sentiment=classification["sentiment"],
        is_abusive=bool(classification.get("is_abusive", False)),
        tags=classification.get("tags", []) or [],
        priority=priority,
        suggested_reply=suggested_reply,
        created_at=datetime.now(timezone.utc),
        feedback=None,
    )

    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return _ticket_to_out(ticket)


@app.get("/tickets/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: str, db: Session = Depends(get_db)):
    """Return a single persisted ticket or raise 404 if it is missing."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return _ticket_to_out(ticket)


@app.get("/tickets", response_model=list[TicketOut])
def list_tickets(
    category: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """List tickets with optional category and priority filtering."""
    query = db.query(Ticket)
    if category:
        query = query.filter(Ticket.category == category)
    if priority:
        query = query.filter(Ticket.priority == priority)
    return [_ticket_to_out(ticket) for ticket in query.order_by(Ticket.created_at.desc()).all()]


@app.post("/tickets/{ticket_id}/feedback", response_model=FeedbackOut)
def add_feedback(ticket_id: str, payload: FeedbackCreate, db: Session = Depends(get_db)):
    """Attach feedback to an existing ticket without re-running classification."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket.feedback = {
        "is_correct": payload.is_correct,
        "note": payload.note,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    db.commit()
    db.refresh(ticket)
    return FeedbackOut(id=ticket.id, feedback=ticket.feedback)
