"""Database setup and ORM model for persisted support tickets.

This module keeps the persistence layer deliberately small so the hackathon build stays easy to explain and run locally with SQLite.
"""

import os
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, Column, DateTime, Integer, JSON, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./tickets.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Ticket(Base):
    """Represents a support ticket and its derived routing metadata."""

    __tablename__ = "tickets"

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    customer_email = Column(String, nullable=False)
    customer_name = Column(String, nullable=True)
    message = Column(String, nullable=False)
    is_enterprise = Column(Boolean, nullable=False, default=False)
    previous_ticket_count = Column(Integer, nullable=False, default=0)
    category = Column(String, nullable=False)
    sentiment = Column(String, nullable=False)
    is_abusive = Column(Boolean, nullable=False, default=False)
    tags = Column(JSON, nullable=False, default=list)
    priority = Column(String, nullable=False)
    suggested_reply = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    feedback = Column(JSON, nullable=True)
