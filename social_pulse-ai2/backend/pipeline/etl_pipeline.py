"""
SocialPulse AI - ETL Pipeline Orchestrator

Orchestrates the complete Extract -> Transform -> Load workflow.
This is the main entry point for all data ingestion.

Business Purpose:
    Automates the full data pipeline from raw API/CSV data to clean,
    analytics-ready records in PostgreSQL. Designed to run on a schedule
    (e.g., daily via cron/Airflow) or triggered manually.

Pipeline Flow:
    1. EXTRACT  — Call collectors (YouTube/Instagram/TikTok/CSV)
    2. TRANSFORM — Normalize schema -> Validate/Quarantine -> Calculate metrics
    3. LOAD     — Upsert to PostgreSQL -> Export to Parquet/CSV
    4. LOG      — Record ingestion run in ingestion_logs table
"""

import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Union, List, Dict, Any, Tuple
import pandas as pd
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database.connection import get_db, test_connection, DatabaseManager
from backend.database.models import Post, EngagementMetric, IngestionLog
from backend.collectors.youtube_collector import YouTubeCollector
from backend.collectors.instagram_collector import InstagramCollector
from backend.collectors.tiktok_collector import TikTokCollector
from backend.collectors.csv_uploader import CSVUploader
from backend.processors.schema_normalizer import SchemaNormalizer
from backend.processors.data_validator import DataValidator
from backend.processors.metric_calculator import MetricCalculator

logger = logging.getLogger(__name__)


class ETLPipeline:
    """Orchestrates the ETL cycle across multiple social platforms."""

    def __init__(self, db_session: Optional[Session] = None) -> None:
        """Initialize pipeline.

        Args:
            db_session: Optional database session. If omitted, opens one dynamically.
        """
        self.db_session = db_session
        self.csv_uploader = CSVUploader()

    def run(
        self,
        platforms: List[str] = ["youtube", "instagram", "tiktok"],
        mock_mode: bool = True,
        limit: int = 100,
    ) -> Dict[str, Any]:
        """Runs the complete ETL pipeline for specified platforms.

        Args:
            platforms: List of platform names to ingest.
            mock_mode: Whether to run collectors in mock mode.
            limit: Number of records to collect per platform.

        Returns:
            dict: High-level metrics summarizing pipeline execution.
        """
        start_time = time.time()
        logger.info(
            f"ETL Pipeline started | platforms={platforms} | mock_mode={mock_mode}"
        )

        summary = {
            "status": "success",
            "total_extracted": 0,
            "total_loaded": 0,
            "total_failed": 0,
            "platforms": {},
            "duration_seconds": 0.0,
        }

        # 1. Run ETL for each platform
        all_clean_data = []

        for platform in platforms:
            platform = platform.lower().strip()
            p_start = time.time()
            logger.info(f"--- Processing Platform: {platform} ---")

            try:
                # Extract
                raw_records = self._extract(platform, mock_mode, limit)
                summary["total_extracted"] += len(raw_records)

                if not raw_records:
                    logger.info(f"No records found for platform: {platform}")
                    self._log_run(platform, "success", 0, 0, 0, time.time() - p_start)
                    summary["platforms"][platform] = {
                        "extracted": 0,
                        "loaded": 0,
                        "failed": 0,
                        "status": "success",
                    }
                    continue

                # Transform
                clean_df, quarantine_df = self._transform(raw_records, platform)

                failed_count = len(quarantine_df)
                passed_count = len(clean_df)
                summary["total_failed"] += failed_count

                # Load
                loaded_count = 0
                if passed_count > 0:
                    loaded_count = self._load(clean_df)
                    summary["total_loaded"] += loaded_count
                    all_clean_data.append(clean_df)

                # Log to DB IngestionLog
                duration = time.time() - p_start
                status_str = "success" if failed_count == 0 else "partial"
                self._log_run(
                    platform, status_str, loaded_count, failed_count, 0, duration
                )

                summary["platforms"][platform] = {
                    "extracted": len(raw_records),
                    "loaded": loaded_count,
                    "failed": failed_count,
                    "status": status_str,
                }

            except Exception as e:
                logger.error(f"ETL failed for platform {platform}: {e}", exc_info=True)
                duration = time.time() - p_start
                self._log_run(
                    platform, "failed", 0, 0, 0, duration, error_message=str(e)
                )
                summary["status"] = "partial"
                summary["platforms"][platform] = {
                    "extracted": 0,
                    "loaded": 0,
                    "failed": 0,
                    "status": "failed",
                }

        # 2. Consolidate and export all data to global files
        if all_clean_data:
            consolidated_df = pd.concat(all_clean_data, ignore_index=True)
            self._export_outputs(consolidated_df)

        summary["duration_seconds"] = round(time.time() - start_time, 2)
        logger.info(
            f"ETL Pipeline completed | status={summary['status']} | "
            f"extracted={summary['total_extracted']} | loaded={summary['total_loaded']} | "
            f"duration={summary['duration_seconds']}s"
        )
        return summary

    def run_csv_ingestion(
        self, file_path: Union[str, Path], platform: Optional[str] = None
    ) -> Dict[str, Any]:
        """Ingests historical data from a CSV file upload.

        Args:
            file_path: Path to the uploaded CSV file.
            platform: Optional explicit platform override.

        Returns:
            dict: Summary metrics.
        """
        start_time = time.time()
        logger.info(
            f"ETL CSV Ingestion started | file={file_path} | platform={platform}"
        )

        p_start = time.time()
        try:
            # 1. Extract & Normalize from CSV
            normalized_df = self.csv_uploader.process_upload(
                file_path, platform=platform
            )
            platform_name = platform or self.csv_uploader._detect_platform(
                normalized_df
            )
            if platform_name == "unknown":
                platform_name = "universal"

            if normalized_df.empty:
                return {"status": "success", "loaded": 0, "failed": 0}

            # Convert normalized DF back to records list so it fits standard transform route
            raw_records = normalized_df.to_dict(orient="records")

            # 2. Transform (Validate, Quarantine, compute KPIs)
            clean_df, quarantine_df = self._transform(raw_records, platform_name)

            # 3. Load
            loaded_count = 0
            if not clean_df.empty:
                loaded_count = self._load(clean_df)

            duration = time.time() - p_start
            status_str = "success" if len(quarantine_df) == 0 else "partial"
            self._log_run(
                f"csv_{platform_name}",
                status_str,
                loaded_count,
                len(quarantine_df),
                0,
                duration,
            )

            # Export if loaded
            if loaded_count > 0:
                self._export_outputs(clean_df, suffix=f"csv_{platform_name}")

            return {
                "status": "success",
                "extracted": len(raw_records),
                "loaded": loaded_count,
                "failed": len(quarantine_df),
                "duration_seconds": round(time.time() - start_time, 2),
            }
        except Exception as e:
            logger.error(f"CSV Ingestion failed: {e}", exc_info=True)
            self._log_run(
                "csv_upload",
                "failed",
                0,
                0,
                0,
                time.time() - p_start,
                error_message=str(e),
            )
            raise

    def _extract(
        self, platform: str, mock_mode: bool, limit: int
    ) -> List[Dict[str, Any]]:
        """Run platform-specific extract collectors."""
        if platform == "youtube":
            collector = YouTubeCollector(mock_mode=mock_mode)
        elif platform == "instagram":
            collector = InstagramCollector(mock_mode=mock_mode)
        elif platform == "tiktok":
            collector = TikTokCollector(mock_mode=mock_mode)
        else:
            raise ValueError(f"Unknown platform extractor: {platform}")

        raw_records = collector.collect(limit=limit)
        logger.info(f"Extracted {len(raw_records)} raw records from {platform}")

        # Save raw JSON for auditing
        if raw_records:
            collector.save_raw(raw_records)

        return raw_records

    def _transform(
        self, raw_data: List[Dict[str, Any]], platform: str
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Runs the complete transformation cycle (Normalize -> Validate/Quarantine -> Compute derived metrics)."""
        # 1. Convert raw list of dicts to DataFrame
        df_raw = pd.DataFrame(raw_data)

        # 2. Normalize schema
        df_normalized = SchemaNormalizer.normalize(df_raw, platform)

        # 3. Validate & Quarantine
        df_clean, df_quarantine, validation_res = DataValidator.clean_and_quarantine(
            df_normalized
        )

        if not df_quarantine.empty:
            logger.warning(
                f"Quarantined {len(df_quarantine)} rows from platform {platform} due to validation errors."
            )
            self._save_quarantine(df_quarantine, platform)

        # 4. Enrich with KPIs and Scores
        df_enriched = MetricCalculator.add_all_metrics(df_clean)

        return df_enriched, df_quarantine

    def _load(self, df: pd.DataFrame) -> int:
        """Upsert clean performance data to the database."""
        # Split DataFrame into posts (dimension) and engagement_metrics (fact) tables
        post_cols = [
            "post_id",
            "platform",
            "topic",
            "content_type",
            "posted_at",
            "title",
            "url",
            "hashtags",
            "caption_length",
            "posting_hour",
            "posting_day_of_week",
        ]
        metric_cols = [
            "post_id",
            "snapshot_date",
            "views",
            "likes",
            "comments",
            "shares",
            "saves",
            "watch_time_minutes",
            "retention_rate",
            "followers_gained",
            "engagement_rate",
            "viral_score",
        ]

        posts_df = df[post_cols].drop_duplicates(subset=["post_id"])
        metrics_df = df[metric_cols]

        # Use injected session or create a new one
        if self.db_session:
            return self._execute_db_load(self.db_session, posts_df, metrics_df)
        else:
            with get_db() as session:
                return self._execute_db_load(session, posts_df, metrics_df)

    def _execute_db_load(
        self, session: Session, posts_df: pd.DataFrame, metrics_df: pd.DataFrame
    ) -> int:
        """Helper to perform bulk upserts using DatabaseManager."""
        # Load posts dimension table (unique on post_id)
        p_count = DatabaseManager.upsert_dataframe(
            session, Post, posts_df, index_elements=["post_id"]
        )

        # Load engagement fact table (unique on post_id, snapshot_date)
        m_count = DatabaseManager.upsert_dataframe(
            session,
            EngagementMetric,
            metrics_df,
            index_elements=["post_id", "snapshot_date"],
        )

        return m_count

    def _export_outputs(self, df: pd.DataFrame, suffix: str = "") -> None:
        """Exports clean performance DataFrame to Parquet and CSV files."""
        # Master consolidated performance file
        processed_dir = settings.app.processed_data_dir
        processed_dir.mkdir(parents=True, exist_ok=True)

        p_name = f"content_performance_{suffix}" if suffix else "content_performance"

        parquet_path = processed_dir / f"{p_name}.parquet"
        csv_path = processed_dir / f"{p_name}.csv"

        try:
            df.to_parquet(parquet_path, index=False, engine="pyarrow")
            df.to_csv(csv_path, index=False)
            logger.info(
                f"Consolidated dataset exported successfully to {parquet_path} and {csv_path}"
            )
        except Exception as e:
            logger.error(f"Failed to export consolidated data files: {e}")

    def _save_quarantine(self, df: pd.DataFrame, platform: str) -> None:
        """Save quarantined invalid data rows for auditing/debugging."""
        processed_dir = settings.app.processed_data_dir
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filepath = processed_dir / f"{platform}_quarantine_{timestamp}.csv"

        try:
            df.to_csv(filepath, index=False)
            logger.warning(f"Quarantined data exported for troubleshooting: {filepath}")
        except Exception as e:
            logger.error(f"Failed to save quarantined data: {e}")

    def _log_run(
        self,
        platform: str,
        status: str,
        records_ingested: int,
        records_failed: int,
        records_skipped: int,
        duration_seconds: float,
        error_message: Optional[str] = None,
    ) -> None:
        """Audits the ETL run by committing metadata to the database."""
        # Use session if present, else manage open/close
        if self.db_session:
            self._write_log_entry(
                self.db_session,
                platform,
                status,
                records_ingested,
                records_failed,
                records_skipped,
                duration_seconds,
                error_message,
            )
        else:
            try:
                with get_db() as session:
                    self._write_log_entry(
                        session,
                        platform,
                        status,
                        records_ingested,
                        records_failed,
                        records_skipped,
                        duration_seconds,
                        error_message,
                    )
            except Exception as e:
                logger.error(f"Failed to write pipeline audit logs: {e}")

    def _write_log_entry(self, session: Session, *args, **kwargs) -> None:
        """Writes log entry to database via SQLAlchemy ORM."""
        log = IngestionLog(
            platform=args[0] if len(args) > 0 else kwargs.get("platform"),
            status=args[1] if len(args) > 1 else kwargs.get("status"),
            records_ingested=(
                args[2] if len(args) > 2 else kwargs.get("records_ingested", 0)
            ),
            records_failed=(
                args[3] if len(args) > 3 else kwargs.get("records_failed", 0)
            ),
            records_skipped=(
                args[4] if len(args) > 4 else kwargs.get("records_skipped", 0)
            ),
            duration_seconds=(
                args[5] if len(args) > 5 else kwargs.get("duration_seconds", 0.0)
            ),
            error_message=args[6] if len(args) > 6 else kwargs.get("error_message"),
        )
        session.add(log)
        session.commit()


if __name__ == "__main__":
    # Command line entry point for quick manual pipeline runs
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s"
    )

    # Quick healthcheck
    if not test_connection():
        logger.error("Database connection check failed. Ensure PostgreSQL is running.")
        logger.info(
            "Initializing pipeline run anyway (mock mode can run on in-memory SQLite if configured in .env)..."
        )

    pipeline = ETLPipeline()
    res = pipeline.run(
        platforms=["youtube", "instagram", "tiktok"], mock_mode=True, limit=50
    )
    print("\n" + "=" * 50)
    print("ETL PIPELINE RUN SUMMARY:")
    print(f"Status: {res['status'].upper()}")
    print(f"Total Extracted: {res['total_extracted']}")
    print(f"Total Loaded: {res['total_loaded']}")
    print(f"Total Failed/Quarantined: {res['total_failed']}")
    print(f"Time Taken: {res['duration_seconds']}s")
    print("=" * 50)
