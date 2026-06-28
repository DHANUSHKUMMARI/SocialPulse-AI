"""Model metadata definition used by the loader and `/model-info` endpoint."""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional


@dataclass
class ModelMetadata:
    name: str
    version: str
    framework: str = "scikit-learn"
    trained_at: Optional[datetime] = None
    feature_columns: Optional[List[str]] = None
    loaded: bool = False
