"""Recommendation API routes for Social Pulse AI.
Provides a GET endpoint to retrieve recommendation data for a given post.
"""

from fastapi import APIRouter, HTTPException, Depends
from ...feature_store.store import FeatureStore
from ...schemas.recommendation import RecommendationResponse
from ..dependencies import get_current_user
from ...recommendation.service import recommend

router = APIRouter(
    prefix="/recommendations",
    tags=["Recommendation"]
)

# Instantiate FeatureStore once
feature_store = FeatureStore()

@router.get("/{post_id}", response_model=RecommendationResponse)
async def get_recommendation(post_id: str, user=Depends(get_current_user)):
    """Retrieve a post by ID and return recommendation data.

    Args:
        post_id: Identifier of the post stored in the feature store.
        user: Current authenticated user (dependency injection).
    """
    post = feature_store.get(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    rec = recommend(post)
    return RecommendationResponse(**rec)
