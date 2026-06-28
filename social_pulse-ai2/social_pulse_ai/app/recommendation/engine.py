"""Pure recommendation functions for Social Pulse AI.
No external dependencies, no classes, no singletons.
"""

from typing import Dict, List
import re


def recommend_action(post: Dict) -> str:
    """Return a suggested action based on post content.
    Placeholder logic – can be expanded.
    """
    # Simple heuristic: if post contains "urgent" suggest "publish immediately"
    text = str(post.get("content", "")).lower()
    return "publish immediately" if "urgent" in text else "publish"


def recommend_platform(post: Dict) -> str:
    """Suggest the best platform based on a simple category field.
    Expected `category` values: 'sports', 'business', 'technology'.
    """
    category = post.get("category", "").lower()
    mapping = {
        "sports": "Instagram",
        "business": "LinkedIn",
        "technology": "Twitter",
    }
    return mapping.get(category, "Facebook")


def recommend_time(post: Dict) -> str:
    """Suggest an optimal posting time.
    Uses a dummy confidence heuristic based on length of content.
    """
    content = str(post.get("content", ""))
    confidence = len(content) / 1000  # dummy confidence
    if confidence > 0.8:
        return "evening"
    elif confidence > 0.4:
        return "afternoon"
    else:
        return "morning"


def recommend_hashtags(post: Dict) -> List[str]:
    """Generate up to 5 hashtags from post text.
    Removes stop‑words and duplicates, lower‑cases, prefixes with '#'.
    """
    text = str(post.get("content", ""))
    words = re.findall(r"[A-Za-z]+", text)
    stop_words = {"the", "is", "and", "of", "to", "a"}
    cleaned = [w.lower() for w in words if w.lower() not in stop_words]
    seen = set()
    tags = []
    for w in cleaned:
        if w not in seen:
            seen.add(w)
            tags.append(f"#{w}")
        if len(tags) >= 5:
            break
    return tags


def recommend(post: Dict) -> Dict:
    """Aggregate all recommendation components into a single dict.
    Also returns a dummy confidence and reason for completeness.
    """
    confidence = len(str(post.get("content", ""))) / 1000.0
    return {
        "action": recommend_action(post),
        "platform": recommend_platform(post),
        "best_time": recommend_time(post),
        "hashtags": recommend_hashtags(post),
        "confidence": confidence,
        "reason": "High confidence prediction. Publish immediately." if confidence > 0.8 else "Standard recommendation.",
    }
