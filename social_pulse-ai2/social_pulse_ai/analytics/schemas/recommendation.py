"""Pydantic schemas for recommendation API responses.
"""

from pydantic import BaseModel, Field
from typing import List


class RecommendationResponse(BaseModel):
    """Schema representing the recommendation payload returned by the API.

    Includes action, platform, best_time, hashtags, confidence score, and reason.
    """

    action: str = Field(..., description="High‑level recommendation action (e.g., Publish, Manual Review, Reject)")
    platform: str = Field(..., description="Suggested social media platform for publishing")
    best_time: str = Field(..., description="Recommended posting time (UTC, HH:MM format)")
    hashtags: List[str] = Field(..., description="List of suggested hashtags")
    confidence: float = Field(..., description="Confidence score used for recommendation, between 0.0 and 1.0")
    reason: str = Field(..., description="Human‑readable explanation of the recommendation")

    class Config:
        schema_extra = {
            "example": {
                "action": "Publish",
                "platform": "Instagram",
                "best_time": "18:00",
                "hashtags": ["#AI", "#SocialPulse", "#Analytics"],
                "confidence": 0.92,
                "reason": "Derived from confidence 0.92"
            }
        }
