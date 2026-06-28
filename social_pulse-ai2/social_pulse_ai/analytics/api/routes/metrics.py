from fastapi import APIRouter, Depends

from ...core.auth import get_current_user
from ...core.metrics import metrics
from ...config import get_settings

router = APIRouter(tags=["Metrics"], prefix="")


@router.get("/metrics")
async def get_metrics(_: str = Depends(get_current_user)):
    settings = get_settings()
    # Ensure metrics fields are up‑to‑date (in case they were not set on startup)
    metrics.environment = settings.ENVIRONMENT
    metrics.api_version = "v1"
    metrics.model_name = settings.MODEL_NAME
    metrics.model_version = settings.MODEL_VERSION
    # model_loaded flag is already set when the model is loaded at startup
    return metrics.to_dict()
