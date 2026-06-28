from pydantic import BaseModel, Field
from typing import List

class RecommendationResponse(BaseModel):
    action: str = Field(..., description="Suggested action for the post")
    platform: str = Field(..., description="Recommended platform")
    best_time: str = Field(..., description="Optimal posting time")
    hashtags: List[str] = Field(..., description="List of recommended hashtags")
    confidence: float = Field(..., description="Confidence score (0-1)")
    reason: str = Field(..., description="Explanation for the recommendation")

    model_config = {
        "json_schema_extra": {
            "example": {
                "action": "publish immediately",
                "platform": "Instagram",
                "best_time": "evening",
                "hashtags": ["#ai", "#analytics", "#socialmedia"],
                "confidence": 0.95,
                "reason": "High confidence prediction. Publish immediately."
            }
        }
    }
