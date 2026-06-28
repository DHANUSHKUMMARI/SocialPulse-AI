"""
SocialPulse AI - Base Collector

Abstract base class that all platform collectors must implement.
Enforces a consistent interface: collect() -> transform/normalize() -> validate()

Business Purpose:
    Ensures all platform collectors are interchangeable. Adding a new
    platform (e.g., Pinterest or LinkedIn) only requires implementing this interface
    — the ETL pipeline requires zero changes. (Open/Closed Principle)
"""

from abc import ABC, abstractmethod
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, TypeVar, ParamSpec
import pandas as pd
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database.models import IngestionLog

logger = logging.getLogger(__name__)

T = TypeVar("T")
P = ParamSpec("P")


class BaseCollector(ABC):
    """Abstract base class for all social media platform data collectors."""

    def __init__(self, platform: str, mock_mode: bool = True) -> None:
        """Initialize collector.

        Args:
            platform: Name of the platform (e.g., 'youtube', 'instagram').
            mock_mode: If True, operates in mock mode returning synthetic data.
        """
        self.platform = platform.lower()
        self.mock_mode = mock_mode
        # Ensure directories exist
        settings.app.ensure_directories()

    @abstractmethod
    def collect(self, limit: int = 100) -> list[dict[str, Any]]:
        """Collect raw data from the platform API or generator.

        Args:
            limit: Maximum number of posts to collect.

        Returns:
            list[dict]: List of raw dictionaries from the platform.
        """
        pass

    @abstractmethod
    def normalize(self, raw_data: list[dict[str, Any]]) -> pd.DataFrame:
        """Transform platform-specific raw data into the unified schema.

        Args:
            raw_data: List of raw dictionaries.

        Returns:
            pd.DataFrame: A normalized pandas DataFrame.
        """
        pass

    def save_raw(self, data: list[dict[str, Any]], prefix: str = "") -> Path:
        """Save raw API response data as JSON to raw directory for audit trail.

        Args:
            data: Raw data list of dicts.
            prefix: Optional prefix for filename.

        Returns:
            Path: The path to the saved file.
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"{prefix or self.platform}_raw_{timestamp}.json"
        filepath = settings.app.raw_data_dir / filename

        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"Saved raw data to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save raw JSON for {self.platform}: {e}")
            raise

    def save_processed(self, df: pd.DataFrame, prefix: str = "") -> Path:
        """Save normalized DataFrame as a high-performance Parquet file.

        Args:
            df: Normalized pandas DataFrame.
            prefix: Optional prefix for filename.

        Returns:
            Path: The path to the saved file.
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"{prefix or self.platform}_processed_{timestamp}.parquet"
        filepath = settings.app.processed_data_dir / filename

        try:
            df.to_parquet(filepath, index=False, engine="pyarrow")
            logger.info(f"Saved processed Parquet data to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save processed Parquet for {self.platform}: {e}")
            raise

    def save_csv(self, df: pd.DataFrame, filename: str = "") -> Path:
        """Save normalized DataFrame as a CSV file (e.g., content_performance.csv).

        Args:
            df: Normalized pandas DataFrame.
            filename: Optional filename. Defaults to '<platform>_processed_<timestamp>.csv'.

        Returns:
            Path: The path to the saved file.
        """
        if not filename:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"{self.platform}_processed_{timestamp}.csv"

        filepath = settings.app.processed_data_dir / filename

        try:
            df.to_csv(filepath, index=False, encoding="utf-8")
            logger.info(f"Saved processed CSV data to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save processed CSV for {self.platform}: {e}")
            raise

    def _retry_request(
        self, func: Callable[P, T], *args: P.args, **kwargs: P.kwargs
    ) -> T:
        """Execute a function with exponential backoff retry logic for API resilience.

        Args:
            func: Function/API call to execute.
            *args: Positional arguments for the function.
            **kwargs: Keyword arguments for the function.

        Returns:
            T: Function return value.
        """
        max_retries = 3
        backoff_factor = 2.0
        delay = 1.0

        for attempt in range(1, max_retries + 1):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                logger.warning(
                    f"API request failed on attempt {attempt}/{max_retries} for {self.platform}: {e}. "
                    f"Retrying in {delay}s..."
                )
                if attempt == max_retries:
                    logger.error(
                        f"Max retries reached. API request failed for {self.platform}."
                    )
                    raise
                time.sleep(delay)
                delay *= backoff_factor

        raise RuntimeError("Unreachable code in retry helper")

    def log_ingestion_run(
        self,
        db: Session,
        status: str,
        records_ingested: int,
        records_failed: int,
        records_skipped: int,
        duration_seconds: float,
        error_message: str = None,
    ) -> IngestionLog:
        """Log the result of an ETL ingestion run to the database.

        Args:
            db: SQLAlchemy session.
            status: Ingestion status ('success', 'partial', 'failed').
            records_ingested: Count of successfully upserted posts.
            records_failed: Count of posts that failed validation.
            records_skipped: Count of skipped posts.
            duration_seconds: Runtime of the collector.
            error_message: Detailed error string if failed.

        Returns:
            IngestionLog: The logged database object.
        """
        try:
            log_entry = IngestionLog(
                platform=self.platform,
                status=status,
                records_ingested=records_ingested,
                records_failed=records_failed,
                records_skipped=records_skipped,
                duration_seconds=duration_seconds,
                error_message=error_message,
            )
            db.add(log_entry)
            db.commit()
            db.refresh(log_entry)
            logger.info(
                f"Ingestion run logged for {self.platform} | status={status} | "
                f"ingested={records_ingested} | failed={records_failed} | duration={duration_seconds:.2f}s"
            )
            return log_entry
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to write ingestion log to DB: {e}")
            # Do not raise here to prevent logging failures from crashing the ETL pipeline
            return None
