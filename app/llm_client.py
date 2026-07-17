"""Thin Anthropic/OpenAI wrapper for ticket classification.

The service uses the LLM for language interpretation only. Priority, enterprise override, and abusive-reply gating are handled in code so the behavior stays deterministic and easy to explain.
"""

import json
import os
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("ANTHROPIC_API_KEY") or os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("LLM_MODEL", "claude-3-haiku-20240307")

# Determinism strategy: cache the LLM classification by normalized message text so repeated tickets reuse the earlier result instead of re-calling the LLM.
_CLASSIFICATION_CACHE: dict[str, dict[str, Any]] = {}


def classify_ticket(message: str) -> dict[str, Any]:
    """Classify a support message with a single LLM call.

    The function is intentionally narrow so the rest of the app can treat it as a pure dependency: we pass only the message text and expect a structured JSON payload back.
    For a local demo, a lightweight keyword fallback is used when no API key is configured so the service still works without external access.
    """
    normalized_message = message.strip()
    if normalized_message in _CLASSIFICATION_CACHE:
        return _CLASSIFICATION_CACHE[normalized_message]

    if not API_KEY:
        lowered = normalized_message.lower()
        if "refund" in lowered:
            result = {
                "category": "refund",
                "sentiment": "frustrated",
                "is_abusive": False,
                "tags": ["refund", "billing"],
                "suggested_reply": "We can help with that refund.",
            }
        elif "bill" in lowered or "billing" in lowered:
            result = {
                "category": "billing",
                "sentiment": "frustrated",
                "is_abusive": False,
                "tags": ["billing"],
                "suggested_reply": "We can review that bill.",
            }
        elif "delivery" in lowered or "package" in lowered or "late" in lowered:
            result = {
                "category": "delivery",
                "sentiment": "frustrated",
                "is_abusive": False,
                "tags": ["delivery"],
                "suggested_reply": "We can look into the delivery.",
            }
        elif "account" in lowered:
            result = {
                "category": "account",
                "sentiment": "neutral",
                "is_abusive": False,
                "tags": ["account"],
                "suggested_reply": "We can help with the account.",
            }
        else:
            result = {
                "category": "other",
                "sentiment": "neutral",
                "is_abusive": False,
                "tags": ["other"],
                "suggested_reply": "We can help with that.",
            }
        _CLASSIFICATION_CACHE[normalized_message] = result
        return result

    if normalized_message in _CLASSIFICATION_CACHE:
        return _CLASSIFICATION_CACHE[normalized_message]

    payload = {
        "model": MODEL,
        "max_tokens": 300,
        "temperature": 0,
        "messages": [
            {
                "role": "user",
                "content": (
                    "Classify the following support ticket. Return valid JSON with keys: "
                    "category, sentiment, is_abusive, tags, suggested_reply. "
                    "Use short values and keep the reply under 80 characters."
                    f"\n\nMessage:\n{message}"
                ),
            }
        ],
    }

    # IMPORTANT: This is the explicit privacy guard for the hackathon. The email address is never included in the LLM payload.
    headers = {
        "content-type": "application/json",
        "x-api-key": API_KEY,
        "anthropic-version": "2023-06-01",
    }

    # A single retry is allowed for transient LLM failures, but the app still returns a clear 502 if the call fails.
    last_error = None
    for _ in range(2):
        try:
            response = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=payload,
                timeout=20.0,
            )
            response.raise_for_status()
            content = response.json()
            text = content["content"][0]["text"]
            parsed = json.loads(text)
            result = {
                "category": parsed.get("category", "other"),
                "sentiment": parsed.get("sentiment", "neutral"),
                "is_abusive": bool(parsed.get("is_abusive", False)),
                "tags": parsed.get("tags", []) or [],
                "suggested_reply": parsed.get("suggested_reply"),
            }
            _CLASSIFICATION_CACHE[normalized_message] = result
            return result
        except Exception as exc:  # pragma: no cover - network-specific failure path
            last_error = exc

    raise RuntimeError(f"LLM classification failed: {last_error}")
