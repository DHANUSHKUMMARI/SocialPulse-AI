from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader
from .logging import get_logger
from ..config import get_settings
from typing import Optional

logger = get_logger(__name__)

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def get_current_user(api_key: Optional[str] = Security(api_key_header)) -> str:
    """Validate the provided API key against the configured value.
    Returns the API key string on success (can be replaced with a user model).
    Raises HTTPException(401) with a generic message on failure.
    """
    settings = get_settings()
    if api_key != settings.SOCIAL_PULSE_API_KEY:
        logger.warning("Authentication failed")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )
    return api_key
