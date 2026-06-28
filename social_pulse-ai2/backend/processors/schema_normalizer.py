"""
SocialPulse AI - Schema Normalizer

Transforms platform-specific raw data into a unified schema.
This is the heart of the 'Transform' step in the ETL pipeline.

Business Purpose:
    Enables the analytics engine, ML models, and dashboard to work
    with a single consistent data format, regardless of which platform
    the data came from. This is the foundation of cross-platform analysis.
"""

import logging
import pandas as pd
from datetime import datetime

logger = logging.getLogger(__name__)


class SchemaNormalizer:
    """Standardizes social media metrics from different platforms into a unified schema."""

    # Target schema columns with explicit typing
    UNIFIED_SCHEMA_COLUMNS = [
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
        "snapshot_date",
    ]

    @classmethod
    def normalize(cls, df: pd.DataFrame, platform: str) -> pd.DataFrame:
        """Transforms a platform DataFrame into the unified SocialPulse AI schema.

        Args:
            df: Input pandas DataFrame.
            platform: Platform name ('youtube', 'instagram', 'tiktok').

        Returns:
            pd.DataFrame: Schema-compliant DataFrame.
        """
        if df.empty:
            return pd.DataFrame(columns=cls.UNIFIED_SCHEMA_COLUMNS)

        # 1. Standardize platform string
        platform_clean = cls._standardize_platform(platform)

        # 2. Make copy and enforce lowercase columns
        df_clean = df.copy()
        df_clean.columns = [col.lower() for col in df_clean.columns]

        # 3. Create schema-compliant output DataFrame
        out_df = pd.DataFrame(index=df_clean.index)

        # Core identification fields
        if "platform" in df_clean.columns and (
            platform_clean == "universal" or not platform_clean
        ):
            out_df["platform"] = df_clean["platform"].apply(cls._standardize_platform)
        else:
            out_df["platform"] = platform_clean

        out_df["post_id"] = (
            df_clean["post_id"].astype(str)
            if "post_id" in df_clean.columns
            else [
                f"{out_df.loc[idx, 'platform'].upper()[:2]}_{idx}"
                for idx in df_clean.index
            ]
        )
        out_df["topic"] = (
            df_clean["topic"].fillna("Uncategorized").astype(str)
            if "topic" in df_clean.columns
            else "Uncategorized"
        )

        # Content Type standardization
        raw_content_type = (
            df_clean["content_type"].astype(str)
            if "content_type" in df_clean.columns
            else "video"
        )
        out_df["content_type"] = raw_content_type.apply(
            lambda x: cls._standardize_content_type(platform_clean, x)
        )

        # Robust date parsing
        posted_at_series = (
            df_clean["posted_at"]
            if "posted_at" in df_clean.columns
            else pd.Series([datetime.utcnow()] * len(df_clean))
        )
        out_df["posted_at"] = cls._parse_dates(posted_at_series)

        # Extract time-based features
        out_df["posting_hour"] = out_df["posted_at"].dt.hour.fillna(0).astype(int)
        out_df["posting_day_of_week"] = (
            out_df["posted_at"].dt.day_name().fillna("Unknown")
        )

        # Meta info
        out_df["title"] = (
            df_clean["title"].fillna("").astype(str)
            if "title" in df_clean.columns
            else ""
        )
        out_df["url"] = (
            df_clean["url"].fillna("").astype(str) if "url" in df_clean.columns else ""
        )
        out_df["hashtags"] = (
            df_clean["hashtags"].fillna("").astype(str)
            if "hashtags" in df_clean.columns
            else ""
        )

        # Numeric conversions (safely casting to correct types, handling NaN)
        out_df["caption_length"] = (
            df_clean["caption_length"].fillna(0).astype(int)
            if "caption_length" in df_clean.columns
            else out_df["title"].str.len()
        )

        # Primary metrics
        out_df["views"] = cls._to_int_series(df_clean, "views")
        out_df["likes"] = cls._to_int_series(df_clean, "likes")
        out_df["comments"] = cls._to_int_series(df_clean, "comments")
        out_df["shares"] = cls._to_int_series(df_clean, "shares")
        out_df["saves"] = cls._to_int_series(df_clean, "saves")

        # Advanced video retention metrics
        out_df["watch_time_minutes"] = cls._to_float_series(
            df_clean, "watch_time_minutes"
        )
        out_df["retention_rate"] = cls._to_float_series(df_clean, "retention_rate")
        out_df["followers_gained"] = cls._to_int_series(df_clean, "followers_gained")

        # Calculated downstream (default to 0.0 initially, calculated in MetricCalculator)
        out_df["engagement_rate"] = cls._to_float_series(
            df_clean, "engagement_rate", default=0.0
        )
        out_df["viral_score"] = cls._to_float_series(
            df_clean, "viral_score", default=0.0
        )

        # Daily snapshots key
        snapshot_date = (
            df_clean["snapshot_date"]
            if "snapshot_date" in df_clean.columns
            else pd.Series([datetime.utcnow().date()] * len(df_clean))
        )
        out_df["snapshot_date"] = pd.to_datetime(snapshot_date).dt.date

        # 4. Enforce strict column ordering
        return out_df[cls.UNIFIED_SCHEMA_COLUMNS]

    @staticmethod
    def _standardize_platform(platform: str) -> str:
        """Standardize platform strings (e.g., YT, YouTube -> youtube)."""
        p = str(platform).strip().lower()
        if p in ["yt", "youtube"]:
            return "youtube"
        elif p in ["ig", "insta", "instagram"]:
            return "instagram"
        elif p in ["tt", "tiktok"]:
            return "tiktok"
        return p

    @staticmethod
    def _standardize_content_type(platform: str, content_type: str) -> str:
        """Maps diverse platform-specific content types into a standard vocabulary."""
        ct = str(content_type).strip().lower()

        # YouTube
        if platform == "youtube":
            if ct in ["short", "shorts"]:
                return "short"
            return "video"  # Default YouTube type

        # Instagram
        elif platform == "instagram":
            if any(x in ct for x in ["reel", "video"]):
                return "reel"
            elif any(x in ct for x in ["carousel", "album", "slideshow"]):
                return "carousel"
            return "image"  # Default Instagram type

        # TikTok
        elif platform == "tiktok":
            if ct in ["live", "livestream"]:
                return "live"
            return "video"  # Default TikTok type

        return ct

    @staticmethod
    def _parse_dates(series: pd.Series) -> pd.Series:
        """Robust date parsing for varied API/CSV formats, converting to timezone-aware UTC."""
        try:
            # Handle cases where dates are already datetime objects
            if pd.api.types.is_datetime64_any_dtype(series):
                return pd.to_datetime(series, utc=True)

            # Attempt parsing
            parsed = pd.to_datetime(series, errors="coerce", utc=True)
            # Fill NaT (not-a-time) with current UTC timestamp
            return parsed.fillna(pd.Timestamp.now(tz="UTC"))
        except Exception as e:
            logger.warning(
                f"Date parsing encountered difficulties: {e}. Fallback to current UTC."
            )
            return pd.Series([pd.Timestamp.now(tz="UTC")] * len(series))

    @staticmethod
    def _to_int_series(df: pd.DataFrame, column: str, default: int = 0) -> pd.Series:
        """Converts a column to an integer series safely, replacing NaN/nulls with default."""
        if column not in df.columns:
            return pd.Series([default] * len(df), index=df.index, dtype=int)
        # Force conversion, coerce errors to NaN, fillna with default, cast to integer
        return (
            pd.to_numeric(df[column], errors="coerce")
            .fillna(default)
            .round()
            .astype(int)
        )

    @staticmethod
    def _to_float_series(
        df: pd.DataFrame, column: str, default: float = 0.0
    ) -> pd.Series:
        """Converts a column to a float series safely, replacing NaN/nulls with default."""
        if column not in df.columns:
            return pd.Series([default] * len(df), index=df.index, dtype=float)
        return pd.to_numeric(df[column], errors="coerce").fillna(default).astype(float)
