# -*- coding: utf-8 -*-
"""SQLAlchemy Core table definitions for the warehouse star schema.
The schema includes dimension tables and fact tables used by the
WarehouseLoaderStage. All surrogate keys are integer autoincrement primary keys.
"""

from sqlalchemy import (
    Table,
    Column,
    Integer,
    String,
    Float,
    Date,
    DateTime,
    MetaData,
    ForeignKey,
    UniqueConstraint,
)

metadata = MetaData()

# ---------------------------------------------------------------------
# Dimension tables
# ---------------------------------------------------------------------
DimPlatform = Table(
    "dim_platform",
    metadata,
    Column("platform_key", Integer, primary_key=True, autoincrement=True),
    Column("platform", String, nullable=False, unique=True),
    UniqueConstraint("platform", name="uq_dim_platform_platform"),
)

DimCategory = Table(
    "dim_category",
    metadata,
    Column("category_key", Integer, primary_key=True, autoincrement=True),
    Column("category", String, nullable=False, unique=True),
    UniqueConstraint("category", name="uq_dim_category_category"),
)

DimContentType = Table(
    "dim_content_type",
    metadata,
    Column("content_type_key", Integer, primary_key=True, autoincrement=True),
    Column("content_type", String, nullable=False, unique=True),
    UniqueConstraint("content_type", name="uq_dim_content_type_content_type"),
)

DimDate = Table(
    "dim_date",
    metadata,
    Column("date_key", Integer, primary_key=True, autoincrement=True),
    Column("date", Date, nullable=False, unique=True),
    UniqueConstraint("date", name="uq_dim_date_date"),
)

# ---------------------------------------------------------------------
# Fact tables
# ---------------------------------------------------------------------
FactPost = Table(
    "fact_post",
    metadata,
    Column("post_key", Integer, primary_key=True, autoincrement=True),
    Column("canonical_id", String, nullable=False, unique=True),
    Column(
        "platform_key", Integer, ForeignKey("dim_platform.platform_key"), nullable=False
    ),
    Column(
        "category_key", Integer, ForeignKey("dim_category.category_key"), nullable=False
    ),
    Column(
        "content_type_key",
        Integer,
        ForeignKey("dim_content_type.content_type_key"),
        nullable=False,
    ),
    Column("date_key", Integer, ForeignKey("dim_date.date_key"), nullable=False),
    # Engineered numeric columns – using Float; nullable where appropriate
    Column("views", Float, nullable=True),
    Column("likes", Float, nullable=True),
    Column("comments", Float, nullable=True),
    Column("shares", Float, nullable=True),
    Column("saves", Float, nullable=True),
    Column("watch_time_minutes", Float, nullable=True),
    Column("retention_rate", Float, nullable=True),
    Column("followers_gained", Float, nullable=True),
    Column("engagement_rate", Float, nullable=True),
    Column("like_ratio", Float, nullable=True),
    Column("comment_ratio", Float, nullable=True),
    Column("share_ratio", Float, nullable=True),
    Column("save_ratio", Float, nullable=True),
    Column("follower_conversion_rate", Float, nullable=True),
    Column("audience_interaction_score", Float, nullable=True),
    Column("creator_growth_score", Float, nullable=True),
    Column("content_quality_score", Float, nullable=True),
    Column("post_hour", Integer, nullable=True),
    Column("post_day", Integer, nullable=True),
    Column("post_dayofweek", Integer, nullable=True),
    Column("post_month", Integer, nullable=True),
    Column("post_quarter", Integer, nullable=True),
    Column("is_weekend", Integer, nullable=True),
    Column("is_short_form", Integer, nullable=True),
    Column("is_video", Integer, nullable=True),
    Column("is_image", Integer, nullable=True),
    Column("is_carousel", Integer, nullable=True),
    Column("log1p_views", Float, nullable=True),
    Column("log1p_likes", Float, nullable=True),
    Column("log1p_comments", Float, nullable=True),
    Column("log1p_shares", Float, nullable=True),
    Column("log1p_saves", Float, nullable=True),
    Column("views_percentile", Float, nullable=True),
    Column("engagement_rate_percentile", Float, nullable=True),
    Column("engagement_per_hour", Float, nullable=True),
    Column("likes_per_hour", Float, nullable=True),
    Column("views_per_hour", Float, nullable=True),
    Column("comment_like_ratio", Float, nullable=True),
    Column("share_like_ratio", Float, nullable=True),
    Column("save_like_ratio", Float, nullable=True),
    Column("share_comment_ratio", Float, nullable=True),
    Column("word_count", Integer, nullable=True),
    Column("average_word_length", Float, nullable=True),
    Column("caption_length", Integer, nullable=True),
    Column("hashtag_count", Integer, nullable=True),
    Column("unique_hashtag_count", Integer, nullable=True),
    Column("posted_at", DateTime, nullable=True),
    Column("url", String, nullable=True),
    Column("content", String, nullable=True),
)

# Placeholder for future comment-level fact table – currently empty.
FactComment = Table(
    "fact_comment",
    metadata,
    Column("comment_key", Integer, primary_key=True, autoincrement=True),
    # Add foreign keys and comment attributes when comment data becomes available.
)

# Export metadata for table creation
__all__ = [
    "metadata",
    "DimPlatform",
    "DimCategory",
    "DimContentType",
    "DimDate",
    "FactPost",
    "FactComment",
]
