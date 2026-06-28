"""Recommendation service for SocialPulse AI.

Provides a set of helper functions that translate a model confidence score (0.0‑1.0)
into actionable recommendation data used by the FastAPI ``/recommendations`` endpoint.
All functions raise ``ValueError`` for invalid confidence values (<0.0 or >1.0).
"""

from typing import List, Dict


# ---------------------------------------------------------------------------
# Helper functions – each implements a single piece of the recommendation logic.
# ---------------------------------------------------------------------------

def _validate_confidence(confidence: float) -> None:
    """Ensure ``confidence`` is in the inclusive range ``[0.0, 1.0]``.
    Raises ``ValueError`` if the value is out of bounds.
    """
    if not (0.0 <= confidence <= 1.0):
        raise ValueError("confidence must be between 0.0 and 1.0")


def recommend_action(confidence: float) -> str:
    """Return a high‑level action based on confidence.

    * ``confidence >= 0.90`` → ``"publish"``
    * ``confidence >= 0.60`` → ``"manual_review"``
    * otherwise               → ``"reject"``
    """
    _validate_confidence(confidence)
    if confidence >= 0.90:
        return "publish"
    if confidence >= 0.60:
        return "manual_review"
    return "reject"


def recommend_best_platform(confidence: float) -> str:
    """Select the optimal platform.

    * ``confidence >= 0.85`` → ``"Instagram"``
    * otherwise               → ``"Twitter"``
    """
    _validate_confidence(confidence)
    return "Instagram" if confidence >= 0.85 else "Twitter"


def recommend_best_time(confidence: float) -> str:
    """Return the recommended posting time.

    For the MVP we use a static optimal window – ``"18:00"`` (UTC).
    The ``confidence`` argument is accepted for future extensibility.
    """
    _validate_confidence(confidence)
    return "18:00"


def recommend_hashtags(confidence: float) -> List[str]:
    """Return a static list of hashtags.

    The list can be extended later; for now it satisfies the required output.
    """
    _validate_confidence(confidence)
    return ["#AI", "#SocialPulse", "#Analytics"]


def recommend(confidence: float) -> Dict[str, any]:
    """Aggregate all recommendation helpers into a single JSON‑serialisable payload.

    The schema matches the API contract:
        {
            "action": "Publish",
            "platform": "Instagram",
            "time": "18:00",
            "hashtags": ["#AI", "#SocialPulse", "#Analytics"]
        }
    """
    action = recommend_action(confidence)
    platform = recommend_best_platform(confidence)
    time = recommend_best_time(confidence)
    hashtags = recommend_hashtags(confidence)
    # Capitalise the first letter of the action for a nicer UI representation.
    return {
        "action": action.capitalize(),
        "platform": platform,
        "time": time,
        "hashtags": hashtags,
    }
