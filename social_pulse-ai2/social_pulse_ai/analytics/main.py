from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError

from .config import get_settings
from .api.routes import router as api_router
from .api.routes.recommendation import router as recommendation_router
from .core.exceptions import (
    http_exception_handler,
    validation_exception_handler,
    generic_exception_handler,
)
from .core.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "Starting Analytics API",
        extra={"version": settings.APP_VERSION, "environment": settings.ENVIRONMENT},
    )
    # Load model once at startup and update metrics
    from .models.loader import ModelLoader
    from .core.metrics import metrics

    _, meta = ModelLoader.load()
    metrics.model_loaded = meta.loaded
    metrics.model_name = meta.name
    metrics.model_version = meta.version
    yield
    logger.info("Stopping Analytics API")


app = FastAPI(
    title=settings.APP_NAME,
    description="Analytics service for Social Pulse AI",
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs" if getattr(settings, "ENABLE_DOCS", True) else None,
    redoc_url="/redoc" if getattr(settings, "ENABLE_REDOC", True) else None,
)

# Include recommendation routes at top level (required for tests / backward compatibility)
app.include_router(recommendation_router)
app.include_router(api_router, prefix=getattr(settings, "API_PREFIX", "/api/v1"))



# Register exception handlers
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)
