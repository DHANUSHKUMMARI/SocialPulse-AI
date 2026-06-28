"""Simple logging utility for SocialPulse AI.

Provides a ``get_logger`` helper that returns a configured ``logging.Logger``
instance. All modules can import ``from ..utils.logger import get_logger``.
"""

import logging
from pathlib import Path

# Default log directory – uses the central config if available, otherwise falls back.
try:
    from ..config import LOG_DIRECTORY, LOG_LEVEL
except Exception:
    LOG_DIRECTORY = "logs"
    LOG_LEVEL = "INFO"

log_path = Path(LOG_DIRECTORY)
log_path.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler(log_path / "app.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)


def get_logger(name: str) -> logging.Logger:
    """Return a named logger.

    The logger inherits the configuration from ``logging.basicConfig`` defined
    above. Modules can call ``get_logger(__name__)`` or provide a custom name.
    """
    return logging.getLogger(name)
