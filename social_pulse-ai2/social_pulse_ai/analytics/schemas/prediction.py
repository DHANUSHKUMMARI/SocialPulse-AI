from pydantic import BaseModel, Field
from uuid import UUID, uuid4
from typing import List, Dict, Any, Optional


class PredictRequest(BaseModel):
    """Request model for a single prediction.
    For now we accept an arbitrary payload under ``features``.
    """

    canonical_id: str = Field(..., description="Unique canonical identifier")
    platform: Optional[str] = Field(
        default=None, description="Platform source, e.g., twitter"
    )
    features: Dict[str, Any]


class PredictResponse(BaseModel):
    """Response model for a single prediction result.

    Includes a sentiment reaction derived from the prediction score.
    """

    prediction: float
    confidence: float
    model_version: str
    processing_time_ms: int
    request_id: UUID = Field(
        default_factory=uuid4,
        description="Unique ID for the request, useful for logging/debugging",
    )
    model_name: str
    reaction: str = Field(
        default="neutral",
        description="Sentiment reaction: positive, negative, or neutral",
    )


class BatchPredictResponse(BaseModel):
    """Response model for batch predictions."""

    predictions: List[PredictResponse]
