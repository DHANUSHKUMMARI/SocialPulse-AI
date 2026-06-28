'''Model Registry API routes.

All endpoints are scoped under `/models` and use typed request/response models.
'''

from fastapi import APIRouter, Depends, HTTPException, status
from typing import List

from ...core.auth import get_current_user
from ...core.metrics import metrics
from ...models.loader import ModelLoader
from ..dependencies.model_registry import get_registry
from ...schemas.model_registry import (
    ActivateModelRequest,
    RollbackModelRequest,
    ModelInfoResponse,
    CurrentModelResponse,
    ReloadModelResponse,
    StatusResponse,
)

router = APIRouter(prefix="/models", tags=["Models"])

@router.get("/", response_model=List[ModelInfoResponse])
def list_models(
    _: str = Depends(get_current_user),
    registry: "ModelRegistry" = Depends(get_registry),
):
    """List all registered models."""
    return registry.list_models()

@router.get("/current", response_model=CurrentModelResponse)
def get_current_model(
    _: str = Depends(get_current_user),
    registry: "ModelRegistry" = Depends(get_registry),
):
    """Return the currently active model (name and version)."""
    try:
        return registry.current_model()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

@router.post(
    "/activate",
    response_model=StatusResponse,
    status_code=status.HTTP_200_OK,
)
def activate_model(
    payload: ActivateModelRequest,
    _: str = Depends(get_current_user),
    registry: "ModelRegistry" = Depends(get_registry),
):
    """Activate a specific model version.

    Returns a simple status payload. ``400`` is raised for missing fields (handled by
    Pydantic), ``404`` for unknown models, and ``409`` if the requested version is
    already active.
    """
    # Detect no‑op activation
    try:
        current = registry.current_model()
        if current.get("name") == payload.name and current.get("version") == payload.version:
            raise HTTPException(status_code=409, detail="Model version already active")
    except FileNotFoundError:
        # No active model yet – proceed
        pass

    try:
        registry.activate_model(payload.name, payload.version)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return StatusResponse(status="activated", detail=None)

@router.post(
    "/rollback",
    response_model=StatusResponse,
    status_code=status.HTTP_200_OK,
)
def rollback_model(
    payload: RollbackModelRequest,
    _: str = Depends(get_current_user),
    registry: "ModelRegistry" = Depends(get_registry),
):
    """Rollback to a previous version of a model."""
    try:
        registry.rollback_model(payload.name, payload.target_version)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return StatusResponse(status="rolled_back", detail=None)

@router.post(
    "/reload",
    response_model=ReloadModelResponse,
    status_code=status.HTTP_200_OK,
)
def reload_model(_: str = Depends(get_current_user)):
    """Reload the cached model and sync global metrics.

    The ``ModelLoader`` singleton refreshes its cached model and metadata; the
    ``MetricsCollector`` singleton is updated accordingly.
    """
    try:
        model, meta = ModelLoader.load()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    # Update global metrics
    metrics.model_loaded = meta.loaded
    metrics.model_name = meta.name
    metrics.model_version = meta.version
    return ReloadModelResponse(
        status="success",
        model_name=meta.name,
        model_version=meta.version,
        loaded=meta.loaded,
    )
