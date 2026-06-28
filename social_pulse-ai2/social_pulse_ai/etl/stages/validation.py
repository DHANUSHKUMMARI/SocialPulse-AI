import time
from datetime import datetime
from typing import List, Dict
import urllib.parse

import pandas as pd

from ..context import PipelineContext
from ..stage_result import StageResult
from ..base import ETLStage
from ..data_quality_report import DataQualityReport
from ..config import (
    REQUIRED_COLUMNS,
    CONTENT_TYPE_MAP,
    SEVERITY_WEIGHTS,
    EXPECTED_FINGERPRINT,
)


# Helper for URL validation using urllib.parse
def is_valid_url(url: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(url)
        return parsed.scheme in ("http", "https") and bool(parsed.hostname)
    except Exception:
        return False


class ValidationStage(ETLStage):
    """Validate the DataFrame produced by previous stages.

    Responsibilities include:
    * Ensuring required columns are present.
    * URL validation (using urllib.parse).
    * Timestamp validation (UTC, no future dates).
    * Numeric business rule validation.
    * Duplicate detection based on (platform, platform_post_id).
    * Content‑type validation per platform.
    * Schema fingerprint drift detection.
    The stage does NOT modify the data – it only reports quality issues.
    """

    name = "ValidationStage"

    def __init__(self, required_columns: List[str] | None = None):
        # Use provided columns or default required set from config
        self.required_columns = required_columns or REQUIRED_COLUMNS

    # ---------------------------------------------------------------------
    # Helper validation methods
    # ---------------------------------------------------------------------
    def _validate_required_columns(self, df: pd.DataFrame) -> List[str]:
        missing = [col for col in self.required_columns if col not in df.columns]
        return [f"Missing required column: {col}" for col in missing]

    def _validate_urls(self, df: pd.DataFrame) -> List[str]:
        warnings = []
        if "url" in df.columns:
            invalid = df["url"].dropna().apply(lambda v: not is_valid_url(str(v)))
            if invalid.any():
                count = invalid.sum()
                warnings.append(f"Column 'url' contains {count} malformed URL(s)")
        return warnings

    def _validate_timestamps(self, df: pd.DataFrame) -> List[str]:
        warnings = []
        ts_cols = [
            c
            for c in df.columns
            if "date" in c.lower() or "time" in c.lower() or c == "posted_at"
        ]
        now_utc = datetime.utcnow()
        for col in ts_cols:
            parsed = pd.to_datetime(df[col], errors="coerce", utc=True)
            if parsed.isna().any():
                warnings.append(
                    f"Column '{col}' has values that cannot be parsed as UTC timestamps"
                )
            else:
                future = parsed > now_utc
                if future.any():
                    warnings.append(
                        f"Column '{col}' contains {future.sum()} future timestamp(s)"
                    )
        return warnings

    def _validate_numeric_business_rules(self, df: pd.DataFrame) -> List[str]:
        warnings = []
        rules = {
            "views": (0, None),
            "likes": (0, None),
            "comments": (0, None),
            "shares": (0, None),
            "saves": (0, None),
            "watch_time_minutes": (0, None),
            "followers_gained": (0, None),
            "retention_rate": (0, 1),
            "engagement_rate": (0, 2),
            "like_ratio": (0, 1),
            "comment_ratio": (0, 1),
            "share_ratio": (0, 1),
            "save_ratio": (0, 1),
            "follower_conversion_rate": (0, 1),
        }
        for col, (min_val, max_val) in rules.items():
            if col in df.columns:
                numeric = pd.to_numeric(df[col], errors="coerce")
                if numeric.isna().any():
                    warnings.append(f"Column '{col}' contains non‑numeric values")
                    continue
                if min_val is not None:
                    below = numeric < min_val
                    if below.any():
                        warnings.append(
                            f"Column '{col}' contains {below.sum()} values below {min_val}"
                        )
                if max_val is not None:
                    above = numeric > max_val
                    if above.any():
                        warnings.append(
                            f"Column '{col}' contains {above.sum()} values above {max_val}"
                        )
        return warnings

    def _detect_duplicates(self, df: pd.DataFrame) -> List[str]:
        if {"platform", "platform_post_id"}.issubset(df.columns):
            dup_mask = df.duplicated(
                subset=["platform", "platform_post_id"], keep=False
            )
            dup_count = dup_mask.sum()
            if dup_count:
                return [
                    f"Detected {dup_count} duplicate row(s) on (platform, platform_post_id) key"
                ]
        return []

    def _validate_content_type(self, df: pd.DataFrame) -> List[str]:
        warnings: List[str] = []
        if "platform" not in df.columns or "content_type" not in df.columns:
            return warnings
        for idx, (platform_raw, ct_raw) in enumerate(
            zip(df["platform"], df["content_type"])
        ):
            platform = str(platform_raw).strip().lower()
            content_type = str(ct_raw).strip().lower()
            allowed = CONTENT_TYPE_MAP.get(platform)
            if allowed is None:
                warnings.append(f"Row {idx}: Unknown platform '{platform}'")
            elif content_type not in allowed:
                warnings.append(
                    f"Row {idx}: Invalid content_type '{content_type}' for platform '{platform}'"
                )
        return warnings

    def _compute_schema_fingerprint(self, df: pd.DataFrame) -> str:
        import hashlib

        fingerprint_source = "|".join(
            [f"{col}:{str(df[col].dtype)}" for col in df.columns]
        )
        return hashlib.sha256(fingerprint_source.encode()).hexdigest()

    def _compute_quality_score(
        self, total_rows: int, severity_counts: Dict[str, int]
    ) -> float:
        if total_rows == 0:
            return 0.0
        penalty = (
            severity_counts.get("INFO", 0) * SEVERITY_WEIGHTS.get("INFO", 0)
            + severity_counts.get("WARNING", 0) * SEVERITY_WEIGHTS.get("WARNING", 0)
            + severity_counts.get("ERROR", 0) * SEVERITY_WEIGHTS.get("ERROR", 0)
            + severity_counts.get("CRITICAL", 0) * SEVERITY_WEIGHTS.get("CRITICAL", 0)
        )
        quality = max(0.0, 100 - (penalty / max(total_rows, 1)) * 100)
        return round(quality, 2)

    # ---------------------------------------------------------------------
    # ETLStage interface implementation
    # ---------------------------------------------------------------------
    def run(self, context: PipelineContext) -> PipelineContext:
        """Execute validation against the DataFrame stored in ``context``."""
        start = time.time()
        context.set_stage(self.name)
        warnings: List[str] = []
        errors: List[str] = []
        df: pd.DataFrame = context.dataframe

        if df.empty:
            warnings.append(
                "ValidationStage: received empty DataFrame – nothing to validate"
            )
            profiling = {}
            fingerprint = ""
        else:
            warnings.extend(self._validate_required_columns(df))
            warnings.extend(self._validate_urls(df))
            warnings.extend(self._validate_timestamps(df))
            warnings.extend(self._validate_numeric_business_rules(df))
            warnings.extend(self._detect_duplicates(df))
            warnings.extend(self._validate_content_type(df))
            profiling = {
                "row_count": len(df),
                "column_count": len(df.columns),
                "null_counts": df.isnull().sum().to_dict(),
                "duplicate_count": int(
                    df.duplicated(
                        subset=["platform", "platform_post_id"], keep=False
                    ).sum()
                ),
                "memory_usage_mb": round(
                    df.memory_usage(deep=True).sum() / (1024 * 1024), 2
                ),
            }
            fingerprint = self._compute_schema_fingerprint(df)
            if EXPECTED_FINGERPRINT and fingerprint != EXPECTED_FINGERPRINT:
                errors.append(
                    "Schema fingerprint drift detected – schema no longer matches expected version"
                )

        severity_counts = {
            "INFO": 0,
            "WARNING": len(warnings),
            "ERROR": len(errors),
            "CRITICAL": 0,
        }
        total_rows = profiling.get("row_count", 0)
        quality_score = self._compute_quality_score(total_rows, severity_counts)
        invalid_rows = severity_counts["ERROR"] + severity_counts["CRITICAL"]
        valid_rows = max(total_rows - invalid_rows, 0)

        quality_report = DataQualityReport(
            total_rows=total_rows,
            rows_out=total_rows,
            valid_rows=valid_rows,
            invalid_rows=invalid_rows,
            duplicate_rows=profiling.get("duplicate_count", 0),
            null_counts=profiling.get("null_counts", {}),
            missing_values={},
            warnings=warnings,
            errors=errors,
            schema_errors=[],
            business_rule_violations=[],
            url_issues=[],
            referential_issues=[],
            severity_counts=severity_counts,
            quality_score=quality_score,
            validation_duration=time.time() - start,
            stage_status=(
                "failed"
                if errors
                else ("completed_with_warnings" if warnings else "completed")
            ),
            extra_metrics={
                "schema_fingerprint": fingerprint,
                "schema_drift_detected": bool(errors),
                "missing_columns": [
                    col for col in self.required_columns if col not in df.columns
                ],
                "valid_rows": valid_rows,
                "invalid_rows": invalid_rows,
            },
        )

        exec_time = time.time() - start
        result = StageResult(
            dataframe=df,
            rows_in=total_rows,
            rows_out=total_rows,
            rows_removed=0,
            warnings=warnings,
            errors=errors,
            execution_time=exec_time,
            status=quality_report.stage_status,
            metadata={
                "profiling": profiling,
                "data_quality_report": quality_report,
            },
        )

        context.metadata["validation"] = result  # type: ignore[index]
        row_cnt = profiling.get("row_count", 0)
        null_pct = 0.0
        dup_rate = 0.0
        if row_cnt:
            total_nulls = sum(profiling.get("null_counts", {}).values())
            null_pct = (
                round(total_nulls / (row_cnt * len(df.columns)) * 100, 2)
                if df.columns.size
                else 0.0
            )
            dup_rate = round(profiling.get("duplicate_count", 0) / row_cnt * 100, 2)
        context.update_metrics(self.name, row_cnt, null_pct, dup_rate)
        context.logger.info(
            "ValidationStage completed",
            extra={
                "stage": self.name,
                "rows": row_cnt,
                "warnings": len(warnings),
                "errors": len(errors),
                "execution_time_s": round(exec_time, 2),
                "status": result.status,
                "severity_counts": severity_counts,
                "quality_score": quality_score,
            },
        )
        return context
