"""Prediction service implementation using a singleton model loader."""

from time import perf_counter
from datetime import datetime
from fastapi import HTTPException
from uuid import uuid4
from typing import List

from ..core.logging import log_prediction
from ..config import get_settings
from ..schemas import PredictRequest, PredictResponse, BatchPredictResponse
from ..models.loader import ModelLoader


class PredictionService:
    """Service class responsible for handling prediction logic.

    Uses a singleton ModelLoader to load the ML model once at application start.
    Validates required feature columns, measures processing time, and returns
    enriched prediction metadata.
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        # Load model once; keep reference for the lifetime of the service.
        # Load model and metadata; model_meta contains feature columns
        self.model, self.model_meta = ModelLoader.load()

    async def _run_prediction(self, request: PredictRequest) -> PredictResponse:
        start = perf_counter()
        # Determine expected feature columns: use metadata if available, else fallback to settings
        expected_features = (
            self.model_meta.feature_columns
            if getattr(self.model_meta, "feature_columns", None)
            else self.settings.FEATURE_COLUMNS
        )
        # If no expected features are defined, return a stub prediction without model inference
        if not expected_features:
            prediction = 0.5
            confidence = 0.9
        else:
            missing = [c for c in expected_features if c not in request.features]
            if missing:
                raise HTTPException(
                    status_code=400,
                    detail=f"Missing feature columns: {missing}",
                )
            if self.model:
                # Preserve column order as defined in expected_features
                feature_vals = [request.features[c] for c in expected_features]
                pred = self.model.predict([feature_vals])[0]
                if hasattr(self.model, "predict_proba"):
                    confidence = float(
                        self.model.predict_proba([feature_vals])[0].max()
                    )
                else:
                    confidence = 1.0
                prediction = float(pred)
            else:
                # Fallback stub response.
                prediction = 0.5
                confidence = 0.9

        elapsed_ms = int((perf_counter() - start) * 1000)
        reaction = (
            "positive"
            if prediction >= 0.66
            else "negative" if prediction <= 0.33 else "neutral"
        )
        request_id = uuid4()
        # Log the prediction event
        log_prediction(
            request_id,
            self.model_meta.version if self.model_meta else self.settings.MODEL_VERSION,
            elapsed_ms,
            prediction,
            confidence,
        )
        return PredictResponse(
            prediction=prediction,
            confidence=confidence,
            model_version=(
                self.model_meta.version
                if self.model_meta
                else self.settings.MODEL_VERSION
            ),
            processing_time_ms=elapsed_ms,
            timestamp=datetime.utcnow().isoformat() + "Z",
            model_name=(
                self.model_meta.name if self.model_meta else self.settings.MODEL_NAME
            ),
            reaction=reaction,
            request_id=request_id,
        )

    async def predict(self, request: PredictRequest) -> PredictResponse:
        return await self._run_prediction(request)

    async def predict_batch(
        self, requests: List[PredictRequest]
    ) -> BatchPredictResponse:
        predictions = [await self._run_prediction(r) for r in requests]
        return BatchPredictResponse(predictions=predictions)
