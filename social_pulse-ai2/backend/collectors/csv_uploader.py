"""
SocialPulse AI - CSV Upload Processor

Handles bulk data ingestion from exported platform CSVs.
Supports: YouTube Analytics Export, Instagram Insights Export, TikTok Analytics Export,
and the SocialPulse Universal CSV format.

Business Purpose:
    Allows creators to upload their existing historical data without API credentials.
    This is Stage B of our hybrid data ingestion strategy, unlocking the platform
    for users who don't have developer API access.
"""

import logging
from pathlib import Path
import pandas as pd
from typing import Optional, Union

from backend.config import settings

logger = logging.getLogger(__name__)


class CSVUploader:
    """Handles parsing, normalizing, and uploading historical social analytics CSVs."""

    def __init__(self, upload_dir: Optional[Union[str, Path]] = None) -> None:
        """Initialize CSV Uploader.

        Args:
            upload_dir: Directory where uploaded CSVs are saved. Defaults to settings.
        """
        self.upload_dir = Path(upload_dir or settings.app.upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def process_upload(
        self, file_path: Union[str, Path], platform: Optional[str] = None
    ) -> pd.DataFrame:
        """Parse, clean, and normalize an uploaded CSV file.

        Args:
            file_path: Absolute path to the uploaded CSV file.
            platform: Optional platform name. If not provided, will auto-detect.

        Returns:
            pd.DataFrame: Normalized DataFrame ready for database insertion.
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Uploaded file not found at: {file_path}")

        logger.info(f"Processing uploaded CSV: {file_path.name}")

        # Read CSV with fallback encodings
        try:
            df = pd.read_csv(file_path)
        except UnicodeDecodeError:
            try:
                df = pd.read_csv(file_path, encoding="latin-1")
            except Exception as e:
                logger.error(f"Failed to read CSV file: {e}")
                raise ValueError(
                    f"Could not read CSV file. Ensure it is a valid comma-separated text file. Error: {e}"
                )

        if df.empty:
            logger.warning("Uploaded CSV file is empty.")
            return pd.DataFrame()

        # Clean column names (strip spaces, lowercase)
        df.columns = [col.strip() for col in df.columns]

        # Detect platform if not explicitly provided
        detected_platform = platform.lower() if platform else self._detect_platform(df)
        logger.info(f"Detected platform: {detected_platform}")

        # Normalize based on platform
        if detected_platform == "youtube":
            return self._normalize_youtube(df)
        elif detected_platform == "instagram":
            return self._normalize_instagram(df)
        elif detected_platform == "tiktok":
            return self._normalize_tiktok(df)
        elif detected_platform == "universal":
            return self._normalize_universal(df)
        else:
            raise ValueError(
                f"Unsupported CSV format. Could not auto-detect platform from columns: {list(df.columns)}. "
                "Please ensure the CSV matches a supported format (YouTube, Instagram, TikTok, or Universal)."
            )

    def _detect_platform(self, df: pd.DataFrame) -> str:
        """Detect the platform of the CSV based on its column headers.

        Args:
            df: Parsed CSV DataFrame.

        Returns:
            str: Detected platform name ('youtube', 'instagram', 'tiktok', 'universal' or 'unknown').
        """
        cols = [c.lower() for c in df.columns]

        # 1. Universal format check
        universal_keys = ["post_id", "platform", "views", "likes", "posted_at"]
        if all(k in cols for k in universal_keys):
            return "universal"

        # 2. YouTube Analytics Export checks
        youtube_keys = ["video title", "video id", "video publish time", "views"]
        if any(k in cols for k in youtube_keys) or "watch time (hours)" in cols:
            return "youtube"

        # 3. Instagram Insights Export checks
        instagram_keys = ["impressions", "reach", "saves", "profile visits"]
        if any(k in cols for k in instagram_keys) or "ig_media_id" in cols:
            return "instagram"

        # 4. TikTok Analytics Export checks
        tiktok_keys = [
            "play count",
            "video description",
            "share count",
            "download count",
        ]
        if any(k in cols for k in tiktok_keys) or "tiktok_id" in cols:
            return "tiktok"

        return "unknown"

    def _normalize_universal(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize SocialPulse Universal CSV format.

        This format already matches our schema closely.
        """
        logger.info("Normalizing Universal CSV format...")

        # Map casing to schema standard
        col_mapping = {
            "post_id": "post_id",
            "platform": "platform",
            "topic": "topic",
            "content_type": "content_type",
            "posted_at": "posted_at",
            "title": "title",
            "url": "url",
            "hashtags": "hashtags",
            "caption_length": "caption_length",
            "views": "views",
            "likes": "likes",
            "comments": "comments",
            "shares": "shares",
            "saves": "saves",
            "watch_time_minutes": "watch_time_minutes",
            "retention_rate": "retention_rate",
            "followers_gained": "followers_gained",
        }

        # Filter and rename
        mapped_cols = {
            col: col_mapping[col.lower()]
            for col in df.columns
            if col.lower() in col_mapping
        }
        df_norm = df.rename(columns=mapped_cols)

        # Ensure platform is lowercase
        if "platform" in df_norm.columns:
            df_norm["platform"] = df_norm["platform"].astype(str).str.lower()

        return df_norm

    def _normalize_youtube(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize YouTube Analytics export format."""
        logger.info("Normalizing YouTube Analytics format...")

        # Build mapping dict mapping typical YT export headers to unified schema
        mapping = {}
        for col in df.columns:
            c_low = col.lower()
            if "video id" in c_low or "video_id" in c_low:
                mapping[col] = "post_id"
            elif "video title" in c_low or "title" in c_low:
                mapping[col] = "title"
            elif "publish time" in c_low or "posted" in c_low or "date" in c_low:
                mapping[col] = "posted_at"
            elif "views" in c_low:
                mapping[col] = "views"
            elif "likes" in c_low:
                mapping[col] = "likes"
            elif "comments" in c_low:
                mapping[col] = "comments"
            elif "shares" in c_low:
                mapping[col] = "shares"
            elif "watch time (hours)" in c_low or "watch_time_hours" in c_low:
                mapping[col] = "watch_time_hours"
            elif "subscribers" in c_low or "followers" in c_low:
                mapping[col] = "followers_gained"

        df_norm = df.rename(columns=mapping)

        # Handle derived fields
        df_norm["platform"] = "youtube"

        # Convert watch time hours to minutes
        if "watch_time_hours" in df_norm.columns:
            df_norm["watch_time_minutes"] = df_norm["watch_time_hours"] * 60.0
            df_norm.drop(columns=["watch_time_hours"], inplace=True)

        # Standardize post_id format
        if "post_id" in df_norm.columns:
            df_norm["post_id"] = df_norm["post_id"].apply(
                lambda x: (
                    f"YT_{x}" if str(x).strip() and not str(x).startswith("YT_") else x
                )
            )

        # Default topic if missing
        if "topic" not in df_norm.columns:
            df_norm["topic"] = "Uncategorized"

        # Estimate content type by watch time
        if (
            "content_type" not in df_norm.columns
            and "watch_time_minutes" in df_norm.columns
            and "views" in df_norm.columns
        ):
            # Avg duration = total watch time / views
            df_norm["content_type"] = df_norm.apply(
                lambda r: (
                    "short"
                    if r["views"] > 0 and (r["watch_time_minutes"] / r["views"]) <= 1.0
                    else "video"
                ),
                axis=1,
            )

        return df_norm

    def _normalize_instagram(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize Instagram Insights export format."""
        logger.info("Normalizing Instagram Insights format...")

        mapping = {}
        for col in df.columns:
            c_low = col.lower()
            if "media id" in c_low or "post id" in c_low or "ig_media_id" in c_low:
                mapping[col] = "post_id"
            elif "caption" in c_low or "title" in c_low or "text" in c_low:
                mapping[col] = "title"
            elif (
                "publish" in c_low
                or "posted" in c_low
                or "timestamp" in c_low
                or "date" in c_low
            ):
                mapping[col] = "posted_at"
            elif "impressions" in c_low or "views" in c_low:
                mapping[col] = "views"
            elif "likes" in c_low:
                mapping[col] = "likes"
            elif "comments" in c_low:
                mapping[col] = "comments"
            elif "saves" in c_low:
                mapping[col] = "saves"
            elif "shares" in c_low:
                mapping[col] = "shares"
            elif "reach" in c_low:
                mapping[col] = "reach"
            elif "followers" in c_low:
                mapping[col] = "followers_gained"

        df_norm = df.rename(columns=mapping)
        df_norm["platform"] = "instagram"

        # Standardize post_id format
        if "post_id" in df_norm.columns:
            df_norm["post_id"] = df_norm["post_id"].apply(
                lambda x: (
                    f"IG_{x}" if str(x).strip() and not str(x).startswith("IG_") else x
                )
            )

        if "topic" not in df_norm.columns:
            df_norm["topic"] = "Uncategorized"

        # Default content type if missing
        if "content_type" not in df_norm.columns:
            df_norm["content_type"] = "image"  # Default fallback

        return df_norm

    def _normalize_tiktok(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize TikTok Analytics export format."""
        logger.info("Normalizing TikTok Analytics format...")

        mapping = {}
        for col in df.columns:
            c_low = col.lower()
            if "video id" in c_low or "tiktok_id" in c_low or "id" in c_low:
                mapping[col] = "post_id"
            elif "description" in c_low or "caption" in c_low or "title" in c_low:
                mapping[col] = "title"
            elif (
                "publish" in c_low
                or "created" in c_low
                or "date" in c_low
                or "time" in c_low
            ):
                mapping[col] = "posted_at"
            elif "play count" in c_low or "views" in c_low or "plays" in c_low:
                mapping[col] = "views"
            elif "likes" in c_low or "digg" in c_low:
                mapping[col] = "likes"
            elif "comments" in c_low:
                mapping[col] = "comments"
            elif "shares" in c_low:
                mapping[col] = "shares"
            elif "saves" in c_low or "favourites" in c_low:
                mapping[col] = "saves"
            elif "followers" in c_low or "subscribers" in c_low:
                mapping[col] = "followers_gained"

        df_norm = df.rename(columns=mapping)
        df_norm["platform"] = "tiktok"
        df_norm["content_type"] = "video"  # Default TikTok format

        # Standardize post_id format
        if "post_id" in df_norm.columns:
            df_norm["post_id"] = df_norm["post_id"].apply(
                lambda x: (
                    f"TT_{x}" if str(x).strip() and not str(x).startswith("TT_") else x
                )
            )

        if "topic" not in df_norm.columns:
            df_norm["topic"] = "Uncategorized"

        return df_norm
