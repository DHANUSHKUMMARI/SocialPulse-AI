"""Router aggregation for analytics API.
Collects health, version, and prediction sub‑routers.
"""

from fastapi import APIRouter

from .health import router as health_router
from .version import router as version_router
from .prediction import router as prediction_router
from .recommendation import router as recommendation_router
from .model_info import router as model_info_router
from .metrics import router as metrics_router

router = APIRouter()
router.include_router(health_router)
router.include_router(version_router)
router.include_router(prediction_router)



router.include_router(model_info_router)
router.include_router(metrics_router)
