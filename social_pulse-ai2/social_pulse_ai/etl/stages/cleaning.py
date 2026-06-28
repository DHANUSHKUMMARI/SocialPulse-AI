# CleaningStage – data cleaning layer

"""CleaningStage – Applies data cleaning operations after validation.

Responsibilities:
* Handle null values (drop rows or impute per column).
* Trim whitespace for string columns.
* Remove duplicate rows (safeguard).
* Produce a :class:`DataQualityReport` summarising cleaning effects.
"""



from typing import Dict, Optional

import urllib.parse
import re
import pandas as pd

from ..config import (
    DEFAULT_FILL_VALUES,
    PLATFORM_ALIASES,
    TIMESTAMP_COLUMNS,
    NUMERIC_COLUMNS,
    CATEGORICAL_COLUMNS,
)

from social_pulse_ai.etl.base import ETLStage
from social_pulse_ai.etl.context import PipelineContext
from social_pulse_ai.etl.stage_result import StageResult
from social_pulse_ai.etl.data_quality_report import DataQualityReport


class CleaningStage(ETLStage):
    """Apply cleaning transformations to the DataFrame produced by the previous stage.

    Parameters
    ----------
    drop_null_rows: bool, default=False
        If True, rows containing any null value are dropped.
    impute_strategy: dict[str, str] | None, default=None
        Mapping of column name to an imputation method ("mean", "median", "mode", "constant").
        For ``constant`` the value must be provided as ``{"column": "constant:VALUE"}``.
    """

    name = "CleaningStage"

    def __init__(
        self,
        drop_null_rows: bool = False,
        impute_strategy: Optional[Dict[str, str]] = None,
    ):
        self.drop_null_rows = drop_null_rows
        self.impute_strategy = impute_strategy or {}

    # ---------------------------------------------------------------------
    # Helper methods
    # ---------------------------------------------------------------------
    def _trim_whitespace(self, df: pd.DataFrame) -> pd.DataFrame:
        """Strip leading/trailing whitespace from all object (string) columns."""
        str_cols = df.select_dtypes(include=["object"]).columns
        for col in str_cols:
            df[col] = df[col].astype(str).str.strip()
        return df

    def _impute(self, df: pd.DataFrame) -> pd.DataFrame:
        """Impute missing values based on the supplied strategy."""
        for col, strategy in self.impute_strategy.items():
            if col not in df.columns:
                continue
            if strategy.startswith("constant:"):
                _, const_val = strategy.split(":", 1)
                df[col] = df[col].fillna(const_val)
            elif strategy == "mean" and pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna(df[col].mean())
            elif strategy == "median" and pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna(df[col].median())
            elif strategy == "mode":
                mode_val = df[col].mode().iloc[0] if not df[col].mode().empty else None
                df[col] = df[col].fillna(mode_val)
        return df

    def _handle_nulls(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply null‑handling according to configuration."""
        orig_rows = len(df)
        if self.drop_null_rows:
            df = df.dropna()
            rows_removed = orig_rows - len(df)
            return df, rows_removed
        else:
            df = self._impute(df)
            return df, 0

    def _remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Drop exact duplicate rows, keeping the first occurrence."""
        return df.drop_duplicates(keep="first")

    # ---------------------------------------------------------------------
    # ETLStage interface
    # ---------------------------------------------------------------------
    def run(self, context: PipelineContext) -> PipelineContext:
        """Execute cleaning on the DataFrame stored in ``context``.

        The cleaned DataFrame replaces ``context.dataframe``. A ``StageResult``
        containing metrics and a :class:`DataQualityReport` is stored in
        ``context.metadata[\"cleaning\"]``.
        """

        start = pd.Timestamp.now()
        context.set_stage(self.name)

        # Store original for audit
        context.metadata["before_cleaning"] = context.dataframe.copy()

        df = context.dataframe.copy()
        rows_before = len(df)

        # 1. Trim whitespace on all string columns
        df = self._trim_whitespace(df)

        # 2. Platform alias normalization
        platform_normalized = 0
        if "platform" in df.columns:
            original = df["platform"].astype(str).str.strip().str.lower()
            df["platform"] = original.map(PLATFORM_ALIASES).fillna(original)
            platform_normalized = (original != df["platform"]).sum()

        # 3. URL normalization (if column exists)
        urls_normalized = 0
        if "url" in df.columns:

            def normalize_url(url):
                if pd.isna(url):
                    return url
                url = str(url).strip()
                # Add default https scheme if missing
                parsed = urllib.parse.urlparse(url)
                if not parsed.scheme:
                    url = "https://" + url
                    parsed = urllib.parse.urlparse(url)
                # Lowercase hostname only
                netloc = parsed.hostname.lower() if parsed.hostname else ""
                # Preserve port if present
                if parsed.port:
                    netloc += f":{parsed.port}"
                # Clean path: remove duplicate slashes
                path = re.sub(r"/+", "/", parsed.path)
                # Remove trailing slash unless root
                if path != "/":
                    path = path.rstrip("/")
                # Rebuild URL without changing query or fragment
                new_url = urllib.parse.urlunparse(
                    (
                        parsed.scheme,
                        netloc,
                        path,
                        parsed.params,
                        parsed.query,
                        parsed.fragment,
                    )
                )
                return new_url

            df["url"] = df["url"].apply(normalize_url)
            # Count changes
            urls_normalized = (df["url"] != context.dataframe["url"]).sum()

        # 4. Timestamp normalization
        timestamps_normalized = 0
        invalid_timestamps = 0
        for col in TIMESTAMP_COLUMNS:
            if col in df.columns:
                parsed = pd.to_datetime(df[col], errors="coerce", utc=True)
                invalid_timestamps += parsed.isna().sum()
                timestamps_normalized += (
                    parsed.notna() & (df[col].astype(str) != parsed.astype(str))
                ).sum()
                df[col] = parsed

        # 5. Numeric conversion and null filling
        numeric_nulls_filled = 0
        for col in NUMERIC_COLUMNS:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
                null_before = df[col].isna().sum()
                fill_val = DEFAULT_FILL_VALUES.get(col)
                if fill_val is not None:
                    df[col] = df[col].fillna(fill_val)
                null_after = df[col].isna().sum()
                numeric_nulls_filled += null_before - null_after

        # 6. Categorical null filling
        categorical_nulls_filled = 0
        for col in CATEGORICAL_COLUMNS:
            if col in df.columns:
                null_before = df[col].isna().sum()
                fill_val = DEFAULT_FILL_VALUES.get(col, "")
                df[col] = df[col].fillna(fill_val)
                null_after = df[col].isna().sum()
                categorical_nulls_filled += null_before - null_after

        # 7. Null handling (drop or impute) – already done above for fill, now optional drop
        df, rows_removed_null = self._handle_nulls(df)

        # 8. Duplicate removal (keep first)
        df = self._remove_duplicates(df)
        rows_after_dup = rows_before - rows_removed_null - len(df)
        duplicates_removed = rows_after_dup

        rows_after = len(df)

        cleaning_metrics = {
            "rows_before": rows_before,
            "rows_after": rows_after,
            "duplicates_removed": duplicates_removed,
            "numeric_nulls_filled": numeric_nulls_filled,
            "categorical_nulls_filled": categorical_nulls_filled,
            "urls_normalized": int(urls_normalized),
            "timestamps_normalized": int(timestamps_normalized),
            "invalid_timestamps": int(invalid_timestamps),
            "platform_aliases_normalized": int(platform_normalized),
        }

        # Build a quick profile for the cleaning stage
        profiling = {
            "row_count": rows_after,
            "null_counts": df.isnull().sum().to_dict(),
            "duplicate_count": duplicates_removed,
            "memory_usage_mb": round(
                df.memory_usage(deep=True).sum() / (1024 * 1024), 2
            ),
        }

        quality_report = DataQualityReport(
            total_rows=rows_before,
            rows_out=rows_after,
            duplicate_rows=duplicates_removed,
            null_counts=profiling["null_counts"],
            warnings=[],
            errors=[],
            stage_status=(
                "completed" if duplicates_removed == 0 else "completed_with_warnings"
            ),
        )

        exec_time = (pd.Timestamp.now() - start).total_seconds()
        result = StageResult(
            dataframe=df,
            rows_in=rows_before,
            rows_out=rows_after,
            rows_removed=duplicates_removed + rows_removed_null,
            warnings=[],
            errors=[],
            execution_time=exec_time,
            status=quality_report.stage_status,
            metadata={
                "profiling": profiling,
                "data_quality_report": quality_report,
                "cleaning_metrics": cleaning_metrics,
            },
        )

        # Store result for downstream stages
        context.metadata["cleaning"] = result  # type: ignore[index]
        context.dataframe = df

        # Update high‑level metrics for the orchestrator summary
        null_pct = 0.0
        dup_rate = 0.0
        if rows_before:
            total_nulls = sum(profiling["null_counts"].values())
            null_pct = (
                round(total_nulls / (rows_before * len(df.columns)) * 100, 2)
                if df.columns.size
                else 0.0
            )
            dup_rate = round(duplicates_removed / rows_before * 100, 2)
        context.update_metrics(self.name, rows_after, null_pct, dup_rate)

        context.logger.info(
            "CleaningStage completed",
            extra={
                "stage": self.name,
                "rows_before": rows_before,
                "rows_after": rows_after,
                "rows_removed": result.rows_removed,
                "null_percent": null_pct,
                "duplicate_rate": dup_rate,
                "execution_time_s": round(exec_time, 2),
                "status": result.status,
                "cleaning_metrics": cleaning_metrics,
            },
        )
        return context
