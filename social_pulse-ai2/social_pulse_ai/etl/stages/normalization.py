"""Normalization stage for SocialPulse ETL.
Transforms the cleaned dataframe into a canonical, analytics‑ready format.
"""

import hashlib
import re
import urllib.parse
import pandas as pd

from ..base import ETLStage
from ..context import PipelineContext
from ..stage_result import StageResult
from ..config import (
    CANONICAL_COLUMN_ORDER,
    HASHTAG_SEPARATOR,
    CATEGORY_NORMALIZATION_MAP,
    CONTENT_TYPE_MAP,
    PLATFORM_ALIASES,
    TIMESTAMP_COLUMNS,
    NUMERIC_COLUMNS,
    SCHEMA_VERSION,
)


class NormalizationStage(ETLStage):
    """Apply a series of deterministic normalizations in a defined order.
    Each helper returns a transformed DataFrame, keeping the stage modular.
    """

    def run(self, context: PipelineContext) -> PipelineContext:
        df = context.dataframe.copy()

        df = self.snake_case_columns(df)
        df = self.standardize_platform(df)
        df = self.normalize_category(df)
        df = self.normalize_content_type(df)
        df = self.normalize_urls(df)
        df = self.normalize_hashtags(df)
        df = self.normalize_timestamps(df)
        df = self.enforce_numeric_types(df)
        df = self.generate_canonical_id(df)
        fingerprint = self.generate_schema_fingerprint(df)
        context.metadata["schema_fingerprint"] = fingerprint
        context.metadata["schema_version"] = SCHEMA_VERSION
        df = self.reorder_columns(df)

        context.dataframe = df
        # Store stage result in metadata for audit
        stage_result = StageResult(
            dataframe=df,
            rows_in=len(df),
            rows_out=len(df),
            rows_removed=0,
            warnings=[],
            errors=[],
            execution_time=0.0,
            status="completed",
            metadata=context.metadata,
        )
        context.metadata["normalization"] = stage_result
        return context

    # -----------------------------------------------------------------
    # Helper methods – each returns a transformed DataFrame
    # -----------------------------------------------------------------
    def snake_case_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        df.columns = [
            re.sub(r"[^a-zA-Z0-9]+", "_", col.lower()).strip("_") for col in df.columns
        ]
        return df

    def standardize_platform(self, df: pd.DataFrame) -> pd.DataFrame:
        df["platform"] = (
            df["platform"]
            .str.lower()
            .map(PLATFORM_ALIASES)
            .fillna(df["platform"].str.lower())
        )
        return df

    def normalize_category(self, df: pd.DataFrame) -> pd.DataFrame:
        df["category"] = (
            df["category"]
            .str.lower()
            .map(CATEGORY_NORMALIZATION_MAP)
            .fillna(df["category"].str.lower())
        )
        return df

    def normalize_content_type(self, df: pd.DataFrame) -> pd.DataFrame:
        def _map(row):
            platform = row["platform"]
            ctype = str(row["content_type"]).lower()
            allowed = CONTENT_TYPE_MAP.get(platform, set())
            return ctype if ctype in allowed else "unknown"

        df["content_type"] = df.apply(_map, axis=1)
        return df

    def normalize_urls(self, df: pd.DataFrame) -> pd.DataFrame:
        def _norm(url: str) -> str:
            if not isinstance(url, str) or not url:
                return ""
            if not (url.startswith("http://") or url.startswith("https://")):
                url = f"https://{url}"
            parsed = urllib.parse.urlparse(url)
            path = "/".join([p for p in parsed.path.split("/") if p])
            cleaned = urllib.parse.urlunparse(
                (
                    parsed.scheme,
                    parsed.netloc.lower(),
                    f"/{path}" if path else "",
                    "",
                    parsed.query,
                    parsed.fragment,
                )
            )
            return cleaned.rstrip("/")

        df["url"] = df["url"].apply(_norm)
        return df

    def normalize_hashtags(self, df: pd.DataFrame) -> pd.DataFrame:
        def _norm(val):
            if pd.isna(val) or not isinstance(val, str):
                return ""
            tags = [t.strip().lower() for t in re.split(r"[ ,;|]+", val) if t.strip()]
            tags = sorted(set(tags))
            return HASHTAG_SEPARATOR.join(tags)

        df["hashtags"] = df["hashtags"].apply(_norm)
        return df

    def normalize_timestamps(self, df: pd.DataFrame) -> pd.DataFrame:
        for col in TIMESTAMP_COLUMNS:
            df[col] = pd.to_datetime(df[col], errors="coerce", utc=True)
        return df

    def enforce_numeric_types(self, df: pd.DataFrame) -> pd.DataFrame:
        for col in NUMERIC_COLUMNS:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Float64")
        return df

    def generate_canonical_id(self, df: pd.DataFrame) -> pd.DataFrame:
        df["canonical_id"] = df.apply(
            lambda row: hashlib.sha256(
                f"{row['platform']}|{row['platform_post_id']}".encode()
            ).hexdigest(),
            axis=1,
        )
        return df

    def generate_schema_fingerprint(self, df: pd.DataFrame) -> str:
        schema_str = ",".join(f"{c}:{dt}" for c, dt in zip(df.columns, df.dtypes))
        return hashlib.sha256(schema_str.encode()).hexdigest()

    def reorder_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        for col in CANONICAL_COLUMN_ORDER:
            if col not in df.columns:
                df[col] = pd.NA
        # Ensure viral_score is a Float64 column, leaving pd.NA for missing values
        if "viral_score" in df.columns:
            df["viral_score"] = pd.to_numeric(
                df["viral_score"], errors="coerce"
            ).astype("Float64")
        return df[CANONICAL_COLUMN_ORDER]
