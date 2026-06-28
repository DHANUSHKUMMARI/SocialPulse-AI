from fastapi import APIRouter, Depends, HTTPException

from ...core.auth import get_current_user
from ...models.loader import ModelLoader

router = APIRouter(tags=["ModelInfo"], prefix="")


@router.get("/model-info")
async def model_info(_: str = Depends(get_current_user)):
    
    # Load model and metadata (cached)
    _, meta = ModelLoader.load()
    if not meta.loaded:
        raise HTTPException(status_code=404, detail="Model not loaded")
    return {
        "name": meta.name,
        "version": meta.version,
        "framework": meta.framework,
        "loaded": meta.loaded,
        # total_weight = sum(weights)  # unuseda.trained_at.isoformat() if meta.trained_at else None,
        "features": meta.feature_columns,
    }
