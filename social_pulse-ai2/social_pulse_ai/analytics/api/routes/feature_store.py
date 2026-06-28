from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional

from ...feature_store.store import FeatureStore

router = APIRouter()

# Initialize FeatureStore instance
feature_store = FeatureStore()


class FeatureIn(BaseModel):
    canonical_id: str = Field(
        ..., description="Unique identifier for the feature record"
    )
    feature: Dict[str, Any] = Field(..., description="Feature dictionary to store")
    validation_kwargs: Optional[Dict[str, Any]] = Field(
        default_factory=dict, description="Optional validation parameters"
    )
    transform_config: Optional[Dict[str, List[str]]] = Field(
        default_factory=dict, description="Optional transformer configuration"
    )


class FeatureUpdate(BaseModel):
    feature: Dict[str, Any] = Field(..., description="Updated feature dictionary")
    validation_kwargs: Optional[Dict[str, Any]] = Field(default_factory=dict)
    transform_config: Optional[Dict[str, List[str]]] = Field(default_factory=dict)


class SearchQuery(BaseModel):
    query: Dict[str, str] = Field(
        ..., description="Key/value pairs to search for in stored JSON data"
    )


@router.post("/feature-store", status_code=status.HTTP_201_CREATED)
def store_feature(item: FeatureIn):
    if feature_store.exists(item.canonical_id):
        raise HTTPException(
            status_code=400, detail="Feature with this canonical_id already exists"
        )
    feature_store.store(
        canonical_id=item.canonical_id,
        feature=item.feature,
        validation_kwargs=item.validation_kwargs,
        transform_config=item.transform_config,
    )
    return {"canonical_id": item.canonical_id}


@router.get("/feature-store/{canonical_id}")
def get_feature(canonical_id: str):
    if not feature_store.exists(canonical_id):
        raise HTTPException(status_code=404, detail="Feature not found")
    return feature_store.get(canonical_id)


@router.put("/feature-store/{canonical_id}")
def update_feature(canonical_id: str, item: FeatureUpdate):
    if not feature_store.exists(canonical_id):
        raise HTTPException(status_code=404, detail="Feature not found")
    feature_store.update(
        canonical_id=canonical_id,
        feature=item.feature,
        validation_kwargs=item.validation_kwargs,
        transform_config=item.transform_config,
    )
    return {"canonical_id": canonical_id}


@router.delete("/feature-store/{canonical_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_feature(canonical_id: str):
    if not feature_store.exists(canonical_id):
        raise HTTPException(status_code=404, detail="Feature not found")
    feature_store.delete(canonical_id)
    return


@router.get("/feature-store/exists/{canonical_id}")
def feature_exists(canonical_id: str):
    return {"exists": feature_store.exists(canonical_id)}


@router.get("/feature-store/list")
def list_features(limit: int = 100, offset: int = 0):
    return feature_store.list(limit=limit, offset=offset)


@router.post("/feature-store/search")
def search_features(body: SearchQuery):
    return feature_store.search(body.query)


@router.get("/feature-store/count")
def count_features():
    return {"count": feature_store.count()}


@router.delete("/feature-store/clear", status_code=status.HTTP_204_NO_CONTENT)
def clear_features():
    feature_store.clear()
    return
