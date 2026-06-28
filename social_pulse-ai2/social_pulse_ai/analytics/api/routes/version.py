"""Version endpoint for the analytics API.
Provides basic deployment metadata.
"""

from fastapi import APIRouter

from ...config import get_settings

router = APIRouter(tags=["Version"])


@router.get("/version")
async def version():
    settings = get_settings()
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "api_version": "v1",
        "environment": settings.ENVIRONMENT,
        "model_version": settings.MODEL_VERSION,
    }
