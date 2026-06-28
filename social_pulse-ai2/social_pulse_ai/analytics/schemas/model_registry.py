"""Pydantic schemas for the Model Registry endpoints."""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Literal, Optional


class ActivateModelRequest(BaseModel):
    """Payload to activate a specific model version."""
    name: str = Field(..., description="Logical model name")
    version: str = Field(..., description="Semantic version to activate")

    class Config:
        json_schema_extra = {
            "example": {"name": "engagement_predictor", "version": "1.2.0"}
        }


class RollbackModelRequest(BaseModel):
    """Payload to roll back a model to a previous version."""
    name: str = Field(..., description="Logical model name")
    target_version: str = Field(..., description="Version to roll back to")

    class Config:
        json_schema_extra = {
            "example": {"name": "engagement_predictor", "target_version": "1.0.0"}
        }


class ModelMetadata(BaseModel):
    """Optional structured metadata for a model entry."""
    framework: Optional[str] = None
    accuracy: Optional[float] = None
    created_at: Optional[str] = None  # ISO 8601 datetime string

class ModelInfoResponse(BaseModel):
    name: str
    version: str
    path: str
    metadata: ModelMetadata = ModelMetadata()


class CurrentModelResponse(BaseModel):
    name: str
    version: str


class ReloadModelResponse(BaseModel):
    status: Literal["success"] = Field(..., description="Result status, always 'success'")
    model_name: str
    model_version: str
    loaded: bool


class StatusResponse(BaseModel):
    status: Literal["success", "activated", "rolled_back", "error"]
    detail: Optional[str] = None
