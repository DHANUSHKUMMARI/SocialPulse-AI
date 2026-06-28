"""Pipeline context used across ETL stages.

It carries run‑level metadata, the working :class:`pandas.DataFrame`, and a logger.
"""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd

from ..utils.logger import get_logger


class PipelineContext:
    """Container for data and metadata passed between ETL stages.

    Attributes
    ----------
    run_id: str
        Unique identifier for the ETL run (UUID4).
    pipeline_version: str
        Version of the pipeline code.
    dataset_version: str
        Version string of the source dataset (e.g., timestamp or git tag).
    dataframe: pandas.DataFrame
        The data being transformed.
    current_stage: str
        The name of the current pipeline stage.
    start_time: datetime
        The start time of the pipeline run.
    metadata: dict
        Arbitrary key‑value pairs collected by stages.
    metrics: dict
        Stage-level quality metrics.
    errors: list
        List of errors encountered.
    warnings: list
        List of warnings encountered.
    logger: logging.Logger
        Logger instance for consistent logging.
    """

    def __init__(
        self,
        dataframe: Optional[pd.DataFrame] = None,
        dataset_version: str = "unknown",
        pipeline_version: str = "1.0.0",
    ):
        self.run_id: str = str(uuid.uuid4())
        self.pipeline_version: str = pipeline_version
        self.dataset_version: str = dataset_version
        self.dataframe: pd.DataFrame = (
            dataframe if dataframe is not None else pd.DataFrame()
        )
        self.current_stage: str = "initialized"
        self.start_time: datetime = datetime.utcnow()
        self.metadata: Dict[str, Any] = {}
        self.metrics: Dict[str, Any] = {}
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.logger = get_logger("etl.pipeline")
        self.logger.info(
            f"ETL run initialized – run_id={self.run_id}, version={self.dataset_version}"
        )

    def set_stage(self, stage: str) -> None:
        """Update the current pipeline stage."""
        self.current_stage = stage
        self.logger.info(f"Transitioning to stage: {stage}")

    def log_error(self, error: str) -> None:
        """Log an error message and add it to the errors list."""
        self.errors.append(error)
        self.logger.error(error)

    def log_warning(self, warning: str) -> None:
        """Log a warning message and add it to the warnings list."""
        self.warnings.append(warning)
        self.logger.warning(warning)

    def update_metrics(
        self, stage: str, row_count: int, null_percent: float, duplicate_rate: float
    ) -> None:
        """Store stage‑level quality metrics in ``self.metrics``."""
        self.metrics[stage] = {
            "row_count": row_count,
            "null_percent": null_percent,
            "duplicate_rate": duplicate_rate,
            "timestamp": datetime.utcnow().isoformat(),
        }
