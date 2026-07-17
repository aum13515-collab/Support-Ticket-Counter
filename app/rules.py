"""Pure priority computation helpers.

This module intentionally contains no I/O so it can be tested and reasoned about without touching the database or the LLM.
"""

PRIORITY_LEVELS = ["Low", "Medium", "High", "Critical"]


def compute_priority(category, sentiment, is_enterprise, previous_ticket_count):
    """Return a deterministic priority from the routing inputs.

    The function is deliberately pure: the same inputs always produce the same output, which keeps the business rules easy to test and prevents LLM randomness from influencing the final priority.
    """

    normalized_category = (category or "other").lower()
    normalized_sentiment = (sentiment or "neutral").lower()

    # RULE: base priority comes from category + sentiment using an explainable mapping.
    # This keeps the escalation path simple: most serious issues start at Medium and anger pushes them up one notch to High.
    if normalized_category in {"billing", "refund", "delivery"}:
        base_priority = "Medium" if normalized_sentiment in {"angry", "frustrated"} else "Low"
    elif normalized_category == "account":
        base_priority = "Medium" if normalized_sentiment in {"angry", "frustrated"} else "Low"
    else:
        base_priority = "Medium" if normalized_sentiment in {"angry", "frustrated"} else "Low"

    priority_index = PRIORITY_LEVELS.index(base_priority)

    # RULE: anger bumps priority by exactly one level, capped at Critical.
    if normalized_sentiment == "angry":
        priority_index = min(priority_index + 1, len(PRIORITY_LEVELS) - 1)

    # RULE: enterprise tickets with three or more prior tickets are forced to at least High.
    if is_enterprise and previous_ticket_count >= 3:
        priority_index = max(priority_index, PRIORITY_LEVELS.index("High"))

    return PRIORITY_LEVELS[priority_index]
