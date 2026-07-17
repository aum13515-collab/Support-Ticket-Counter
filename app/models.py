"""Pydantic request and response models used by the FastAPI routes.

The schemas are kept compact on purpose so the API surface is easy to reason about during a demo.
"""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class TicketCreate(BaseModel):
    """Input payload for creating a new ticket."""

    customer_email: str = Field(min_length=1)
    customer_name: Optional[str] = None
    message: str = Field(min_length=1)
    is_enterprise: bool = False
    previous_ticket_count: int = Field(default=0, ge=0)


class FeedbackCreate(BaseModel):
    """Feedback payload attached to an existing ticket."""

    is_correct: bool
    note: Optional[str] = None


class TicketOut(BaseModel):
    """Response shape for a ticket record."""

    id: str
    customer_email: str
    customer_name: Optional[str]
    message: str
    is_enterprise: bool
    previous_ticket_count: int
    category: str
    sentiment: str
    is_abusive: bool
    tags: list[str]
    priority: str
    suggested_reply: Optional[str]
    created_at: datetime
    feedback: Optional[dict[str, Any]] = None


class FeedbackOut(BaseModel):
    """Response shape after feedback is attached."""

    id: str
    feedback: dict[str, Any]
