"""Unified Pydantic schema for content performance records.

All collector pipelines ultimately produce dictionaries that conform to this model.
The schema includes raw fields as well as the computed metric columns that are
stored in the PostgreSQL ``posts`` table.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional, Dict

from pydantic import BaseModel, HttpUrl, validator, Field

PlatformLiteral = Literal["youtube", "instagram"]
CategoryLiteral = Literal[
    "Career",
    "Education",
    "Technology",
    "Finance",
    "Mental Health",
    "Productivity",
    "Fitness",
    "Relationships",
]


class PostSchema(BaseModel):
    # Primary identifier – unique across all platforms
    id: str = Field(..., description="Global unique identifier for the post")
    platform: PlatformLiteral = Field(..., description="Source platform")
    platform_post_id: str = Field(
        ..., description="Identifier used by the source platform"
    )
    content: str = Field(..., description="Raw textual or media description")
    posted_at: datetime = Field(..., description="Timestamp of the original post")
    url: HttpUrl = Field(..., description="Public URL of the post")
    category: CategoryLiteral = Field(..., description="Content category/tag")
    metrics: Dict[str, int] = Field(
        default_factory=dict,
        description="Engagement metrics from the source (likes, views, comments, ...)",
    )

    # Computed fields – optional because they are added later in the pipeline
    engagement_rate: Optional[float] = None
    viral_score: Optional[float] = None
    like_ratio: Optional[float] = None
    comment_ratio: Optional[float] = None
    share_ratio: Optional[float] = None
    save_ratio: Optional[float] = None
    follower_conversion_rate: Optional[float] = None

    @validator("metrics")
    def non_negative_metrics(cls, v: dict) -> dict:
        """Ensure all numeric metric values are non‑negative integers."""
        for key, value in v.items():
            if not isinstance(value, int) or value < 0:
                raise ValueError(
                    f"Metric '{key}' must be a non‑negative integer, got {value}"
                )
        return v

    @validator("posted_at")
    def timestamp_not_future(cls, v: datetime) -> datetime:
        """Reject timestamps that lie in the future (relative to now)."""
        if v > datetime.utcnow():
            raise ValueError("posted_at timestamp cannot be in the future")
        return v

    class Config:
        orm_mode = True
        anystr_strip_whitespace = True
