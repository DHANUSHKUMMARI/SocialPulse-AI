"""Recommendation service for Social Pulse AI.

Provides pure functions to generate recommendation data based on a post dict.
The main public API is `recommend(post: dict) -> dict`.
"""

from typing import List, Dict, Any
import logging

# Configure module logger (application config may override)
logger = logging.getLogger(__name__)


def _validate_confidence(confidence: float) -> None:
    """Ensure ``confidence`` is in the inclusive range ``[0.0, 1.0]``.
    Raises ``ValueError`` if out of bounds.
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
    """Select the optimal platform based on confidence.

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


def recommend_hashtags(content: str) -> List[str]:
    """Return a static list of hashtags.

    The list can be extended later; for now it satisfies the required output.
    Duplicate entries are removed to guarantee uniqueness.
    """
    hashtags = ["#AI", "#SocialPulse", "#Analytics"]
    seen = set()
    unique_hashtags = []
    for tag in hashtags:
        if tag not in seen:
            seen.add(tag)
            unique_hashtags.append(tag)
    return unique_hashtags


def _normalize_platform(platform: str) -> str:
    """Normalize platform strings to a canonical capitalised form.

    Supported platforms: ``instagram``, ``twitter``, ``tiktok`` (case‑insensitive).
    Unknown or empty values return ``None``.
    """
    if not platform:
        return None
    normalized = platform.strip().lower()
    mapping = {
        "instagram": "Instagram",
        "twitter": "Twitter",
        "tiktok": "TikTok",
    }
    return mapping.get(normalized)


def recommend_platform(post: Dict) -> str:
    """Determine platform recommendation.

    If the post already specifies a ``platform`` field it is honoured after
    normalisation; otherwise the heuristic ``recommend_best_platform`` based on
    confidence is used.
    """
    raw_platform = post.get("platform")
    normalized = _normalize_platform(raw_platform)
    if normalized:
        return normalized
    confidence = float(post.get("confidence", 0.5))
    return recommend_best_platform(confidence)


def recommend(post: Dict[str, Any]) -> Dict[str, Any]:
    """Aggregate recommendation data for a given post.

    Extracts ``confidence`` (default ``0.5``) and ``content`` from the provided
    ``post`` dict, then composes the final payload. All fields are guaranteed to
    be present and deterministic.
    """
    confidence = float(post.get("confidence", 0.5))
    _validate_confidence(confidence)
    action = recommend_action(confidence)
    platform = recommend_platform(post)
    best_time = recommend_best_time(confidence)
    hashtags = recommend_hashtags(post.get("content", ""))
    payload = {
        "action": action.capitalize(),
        "platform": platform,
        "best_time": best_time,
        "hashtags": hashtags,
        "confidence": confidence,
        "reason": f"Derived from confidence {confidence:.2f}",
    }
    logger.info(
        "Generated recommendation",
        extra={
            "post_id": post.get("id"),
            "confidence": confidence,
            "platform": platform,
            "action": action,
        },
    )
    return payload
