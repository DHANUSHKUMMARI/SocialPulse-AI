"""Initialize the schemas package for analytics API.

Exports:
- PredictRequest
- PredictResponse
- BatchPredictResponse
"""

from .prediction import PredictRequest, PredictResponse, BatchPredictResponse

__all__ = ["PredictRequest", "PredictResponse", "BatchPredictResponse"]
