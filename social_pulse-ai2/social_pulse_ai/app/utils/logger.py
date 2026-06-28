"""Utility to provide configured loggers for each component.

Creates a logs/ directory (if missing) and configures rotating JSON log files
for application, collector, ETL, analytics, and ML components.
"""

import logging
import logging.config
from pathlib import Path

# Determine the logs directory relative to this file (two levels up)
LOG_DIR = Path(__file__).resolve().parents[2] / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "format": '{"time":"%(asctime)s","level":"%(levelname)s","name":"%(name)s","message":"%(message)s"}',
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
    },
    "handlers": {
        "app_file": {
            "class": "logging.handlers.TimedRotatingFileHandler",
            "level": "INFO",
            "formatter": "json",
            "filename": str(LOG_DIR / "application.log"),
            "when": "midnight",
            "backupCount": 7,
        },
        "collector_file": {
            "class": "logging.handlers.TimedRotatingFileHandler",
            "level": "INFO",
            "formatter": "json",
            "filename": str(LOG_DIR / "collector.log"),
            "when": "midnight",
            "backupCount": 7,
        },
        "etl_file": {
            "class": "logging.handlers.TimedRotatingFileHandler",
            "level": "INFO",
            "formatter": "json",
            "filename": str(LOG_DIR / "etl.log"),
            "when": "midnight",
            "backupCount": 7,
        },
        "analytics_file": {
            "class": "logging.handlers.TimedRotatingFileHandler",
            "level": "INFO",
            "formatter": "json",
            "filename": str(LOG_DIR / "analytics.log"),
            "when": "midnight",
            "backupCount": 7,
        },
        "ml_file": {
            "class": "logging.handlers.TimedRotatingFileHandler",
            "level": "INFO",
            "formatter": "json",
            "filename": str(LOG_DIR / "ml.log"),
            "when": "midnight",
            "backupCount": 7,
        },
    },
    "loggers": {
        "social_pulse_ai": {
            "handlers": ["app_file"],
            "level": "INFO",
            "propagate": False,
        },
        "collector": {
            "handlers": ["collector_file"],
            "level": "INFO",
            "propagate": False,
        },
        "etl": {"handlers": ["etl_file"], "level": "INFO", "propagate": False},
        "analytics": {
            "handlers": ["analytics_file"],
            "level": "INFO",
            "propagate": False,
        },
        "ml": {"handlers": ["ml_file"], "level": "INFO", "propagate": False},
    },
}

logging.config.dictConfig(LOGGING_CONFIG)


def get_logger(name: str) -> logging.Logger:
    """Return a logger for the specified component name."""
    return logging.getLogger(name)
