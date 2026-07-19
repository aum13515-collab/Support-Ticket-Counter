"""Thin Anthropic/OpenAI wrapper for ticket classification.

The service uses the LLM for language interpretation only. Priority, enterprise override, and abusive-reply gating are handled in code so the behavior stays deterministic and easy to explain.
"""

import json
import os
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
API_KEY = ANTHROPIC_API_KEY or OPENAI_API_KEY
LLM_PROVIDER = "anthropic" if ANTHROPIC_API_KEY else "openai" if OPENAI_API_KEY else None
DEFAULT_MODEL = "claude-3-haiku-20240307" if LLM_PROVIDER == "anthropic" else "gpt-4o-mini"
MODEL = os.getenv("LLM_MODEL", DEFAULT_MODEL)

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
        # Lightweight fallback classifier for local demos.
        # Add explicit abusive keyword detection so obvious threats/insults suppress replies.
        lowered = normalized_message.lower()
        ABUSIVE_KEYWORDS = [
            "fuck",
            "idiot",
            "you are useless",
            "i will destroy",
            "i will kill",
            "stupid",
            "motherf",
        ]

        is_abusive = any(k in lowered for k in ABUSIVE_KEYWORDS)

        if "refund" in lowered:
            result = {
                "category": "refund",
                "sentiment": "frustrated",
                "is_abusive": is_abusive,
                "tags": ["refund", "billing"],
                "suggested_reply": None if is_abusive else "We can help with that refund.",
            }
        elif "bill" in lowered or "billing" in lowered:
            result = {
                "category": "billing",
                "sentiment": "frustrated",
                "is_abusive": is_abusive,
                "tags": ["billing"],
                "suggested_reply": None if is_abusive else "We can review that bill.",
            }
        elif "delivery" in lowered or "package" in lowered or "late" in lowered:
            result = {
                "category": "delivery",
                "sentiment": "frustrated",
                "is_abusive": is_abusive,
                "tags": ["delivery"],
                "suggested_reply": None if is_abusive else "We can look into the delivery.",
            }
        elif "account" in lowered:
            result = {
                "category": "account",
                "sentiment": "neutral",
                "is_abusive": is_abusive,
                "tags": ["account"],
                "suggested_reply": None if is_abusive else "We can help with the account.",
            }
        else:
            result = {
                "category": "other",
                "sentiment": "neutral",
                "is_abusive": is_abusive,
                "tags": ["other"],
                "suggested_reply": None if is_abusive else "We can help with that.",
            }

        # Cache and return the deterministic fallback result.
        _CLASSIFICATION_CACHE[normalized_message] = result
        # Log classification for demo visibility (prints to uvicorn console).
        print(f"[llm_client:fallback] message={normalized_message!r} classification={result}")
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
    if LLM_PROVIDER == "anthropic":
        headers = {
            "content-type": "application/json",
            "x-api-key": API_KEY,
            "anthropic-version": "2023-06-01",
        }
        url = "https://api.anthropic.com/v1/messages"
        request_body = payload
    else:
        headers = {
            "content-type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        }
        url = "https://api.openai.com/v1/chat/completions"
        request_body = payload

    # A single retry is allowed for transient LLM failures, but the app still returns a clear 502 if the call fails.
    last_error = None
    for _ in range(2):
        try:
            response = httpx.post(
                url,
                headers=headers,
                json=request_body,
                timeout=20.0,
            )
            response.raise_for_status()
            content = response.json()
            if LLM_PROVIDER == "anthropic":
                text = content["content"][0]["text"]
            else:
                text = content["choices"][0]["message"]["content"]
            parsed = json.loads(text)

            # Conservative abusive detection: honor the LLM flag but also check for
            # obvious abusive keywords in the message so demo behavior is predictable.
            ABUSIVE_KEYWORDS = [
                "fuck",
                "idiot",
                "you are useless",
                "i will destroy",
                "i will kill",
                "stupid",
                "motherf",
            ]

            parsed_abusive = bool(parsed.get("is_abusive", False))
            keyword_abusive = any(k in normalized_message.lower() for k in ABUSIVE_KEYWORDS)
            is_abusive = parsed_abusive or keyword_abusive

            suggested = parsed.get("suggested_reply")
            if is_abusive:
                suggested = None

            result = {
                "category": parsed.get("category", "other"),
                "sentiment": parsed.get("sentiment", "neutral"),
                "is_abusive": is_abusive,
                "tags": parsed.get("tags", []) or [],
                "suggested_reply": suggested,
            }

            _CLASSIFICATION_CACHE[normalized_message] = result
            print(f"[llm_client:llm] message={normalized_message!r} parsed={parsed} final={result}")
            return result
        except Exception as exc:  # pragma: no cover - network-specific failure path
            last_error = exc

    raise RuntimeError(f"LLM classification failed: {last_error}")
