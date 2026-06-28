import logging
from uuid import UUID
from ..config import get_settings


def get_logger(name: str) -> logging.Logger:
    """Return a logger configured with the LOG_LEVEL from settings.
    The logger is created with ``logging.getLogger(name)`` and its level is set
    according to the ``LOG_LEVEL`` environment variable (default ``INFO``).
    """
    settings = get_settings()
    logger = logging.getLogger(name)
    level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    logger.setLevel(level)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.propagate = False
    return logger


def log_prediction(
    request_id: UUID,
    model_version: str,
    processing_time_ms: int,
    prediction: float,
    confidence: float,
) -> None:
    """Log a structured prediction event.

    Parameters
    ----------
    request_id: UUID
        Unique identifier for the request (generated per‑prediction).
    model_version: str
        Version of the model used for inference.
    processing_time_ms: int
        Time taken for the prediction (milliseconds).
    prediction: float
        Predicted score.
    confidence: float
        Confidence associated with the prediction.
    """
    logger = get_logger("prediction")
    # Create a JSON‑compatible dict for easy ingestion.
    log_entry = {
        "request_id": str(request_id),
        "model_version": model_version,
        "processing_time_ms": processing_time_ms,
        "prediction": prediction,
        "confidence": confidence,
    }
    logger.info(log_entry)
