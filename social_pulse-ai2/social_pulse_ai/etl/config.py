# etl/config.py
"""Configuration constants for the SocialPulse ETL pipeline.
import hashlib
Centralizes required columns, content‑type mappings, severity weights,
and schema fingerprint placeholder.
"""

# Required columns for production validation and cleaning
REQUIRED_COLUMNS = [
    "platform",
    "platform_post_id",
    "content",
    "posted_at",
    "url",
    "category",
    "content_type",
    "hashtags",
    "views",
    "likes",
    "comments",
    "shares",
    "saves",
    "watch_time_minutes",
    "retention_rate",
    "engagement_rate",
    "like_ratio",
    "comment_ratio",
    "share_ratio",
    "save_ratio",
    "follower_conversion_rate",
    "followers_gained",
]

# Platform to allowed content_type mapping (case‑insensitive)
CONTENT_TYPE_MAP = {
    "youtube": {"video", "short"},
    "instagram": {"image", "carousel", "reel"},
}

# Expected platforms set for validation
EXPECTED_PLATFORMS = {"youtube", "instagram"}

# Severity weights used in quality‑score calculation (normalized)
SEVERITY_WEIGHTS = {
    "INFO": 0.00,
    "WARNING": 0.10,
    "ERROR": 0.50,
    "CRITICAL": 1.00,
}

# Expected schema fingerprint (set after a known‑good schema is generated)
EXPECTED_FINGERPRINT = "<PLACEHOLDER>"

# ---- Cleaning stage configuration ----
# Default fill values per column (used when cleaning missing data)
DEFAULT_FILL_VALUES = {
    "views": 0,
    "likes": 0,
    "comments": 0,
    "shares": 0,
    "saves": 0,
    "watch_time_minutes": 0.0,
    "retention_rate": 0.0,
    "followers_gained": 0,
    "content": "",
    "hashtags": "",
    "category": "unknown",
    "content_type": "unknown",
}

# Platform alias map for standardization (case‑insensitive)
PLATFORM_ALIASES = {
    "yt": "youtube",
    "youtube": "youtube",
    "insta": "instagram",
    "ig": "instagram",
    "instagram": "instagram",
}

# Columns that contain timestamps and should be normalized to UTC
TIMESTAMP_COLUMNS = ["posted_at"]

# Numeric columns that should be coerced to numeric dtype
NUMERIC_COLUMNS = [
    "views",
    "likes",
    "comments",
    "shares",
    "saves",
    "watch_time_minutes",
    "retention_rate",
    "followers_gained",
    "engagement_rate",
    "like_ratio",
    "comment_ratio",
    "share_ratio",
    "save_ratio",
    "follower_conversion_rate",
]

# Categorical columns that should be filled with defaults when missing
CATEGORICAL_COLUMNS = [
    "platform",
    "category",
    "content_type",
    "hashtags",
]

# Canonical column order
CANONICAL_COLUMN_ORDER = [
    "canonical_id",
    "platform",
    "platform_post_id",
    "content",
    "category",
    "content_type",
    "posted_at",
    "url",
    "hashtags",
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
    "like_ratio",
    "comment_ratio",
    "share_ratio",
    "save_ratio",
    "follower_conversion_rate",
]

HASHTAG_SEPARATOR = "|"

SCHEMA_VERSION = "1.0.0"

CATEGORY_NORMALIZATION_MAP = {
    "technology": "technology",
    "tech": "technology",
    "career": "career",
    "education": "education",
    "finance": "finance",
    "fitness": "fitness",
    "mental health": "mental_health",
    "relationships": "relationships",
    "productivity": "productivity",
}
