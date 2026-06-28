"""Prediction endpoints for the analytics API.
Provides single and batch prediction routes protected by API‑key auth.
"""

from fastapi import APIRouter, Depends, HTTPException

from ...core.auth import get_current_user
from ...config import get_settings
from ...schemas import PredictRequest, PredictResponse, BatchPredictResponse
from ...services.prediction_service import PredictionService

router = APIRouter(tags=["Prediction"])

# Instantiate a single service instance for reuse
prediction_service = PredictionService()


@router.post("/predict", response_model=PredictResponse)
async def predict(
    request: PredictRequest,
    _: str = Depends(get_current_user),
):
    return await prediction_service.predict(request)


@router.post("/batch-predict", response_model=BatchPredictResponse)
async def batch_predict(
    requests: list[PredictRequest],
    _: str = Depends(get_current_user),
):
    settings = get_settings()
    if len(requests) > settings.MAX_BATCH_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"Maximum batch size is {settings.MAX_BATCH_SIZE}",
        )
    return await prediction_service.predict_batch(requests)
