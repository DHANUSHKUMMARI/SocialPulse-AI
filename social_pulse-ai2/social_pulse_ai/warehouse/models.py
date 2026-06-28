# -*- coding: utf-8 -*-
"""SQLAlchemy ORM models for the warehouse star schema.
All tables include a ``run_id`` foreign key where appropriate for lineage.
"""

from datetime import datetime
import uuid

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Date,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


# ---------------------------------------------------------------------
# ETL run tracking
# ---------------------------------------------------------------------
class ETLRun(Base):
    __tablename__ = "etl_run"
    run_id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    pipeline_version = Column(String, nullable=False)
    dataset_version = Column(String, nullable=False)
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    finished_at = Column(DateTime, nullable=True)

    # Relationships
    # Removed dimensions relationship to avoid missing foreign keys


# ---------------------------------------------------------------------
# Dimension tables
# ---------------------------------------------------------------------
class DimPlatform(Base):
    __tablename__ = "dim_platform"
    platform_key = Column(Integer, primary_key=True, autoincrement=True)
    platform_name = Column(String, nullable=False, unique=True)
    # optional foreign key to ETLRun if you want versioning per run
    # run_id = Column(String, ForeignKey("etl_run.run_id"))
    # etl_run = relationship("ETLRun", back_populates="dimensions")


class DimCategory(Base):
    __tablename__ = "dim_category"
    category_key = Column(Integer, primary_key=True, autoincrement=True)
    category_name = Column(String, nullable=False, unique=True)


class DimContentType(Base):
    __tablename__ = "dim_content_type"
    content_type_key = Column(Integer, primary_key=True, autoincrement=True)
    content_type_name = Column(String, nullable=False, unique=True)


class DimDate(Base):
    __tablename__ = "dim_date"
    date_key = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, unique=True)


# ---------------------------------------------------------------------
# Staging table – holds engineered rows before they are moved to facts
# ---------------------------------------------------------------------
class StagingPost(Base):
    __tablename__ = "staging_post"
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("etl_run.run_id"), nullable=False)
    canonical_id = Column(String, nullable=False)
    platform = Column(String, nullable=False)
    platform_post_id = Column(String, nullable=True)
    # All engineered columns – a subset is shown; add others as needed
    views = Column(Float, nullable=True)
    likes = Column(Float, nullable=True)
    comments = Column(Float, nullable=True)
    shares = Column(Float, nullable=True)
    saves = Column(Float, nullable=True)
    watch_time_minutes = Column(Float, nullable=True)
    retention_rate = Column(Float, nullable=True)
    followers_gained = Column(Float, nullable=True)
    engagement_rate = Column(Float, nullable=True)
    like_ratio = Column(Float, nullable=True)
    comment_ratio = Column(Float, nullable=True)
    share_ratio = Column(Float, nullable=True)
    save_ratio = Column(Float, nullable=True)
    follower_conversion_rate = Column(Float, nullable=True)
    audience_interaction_score = Column(Float, nullable=True)
    creator_growth_score = Column(Float, nullable=True)
    content_quality_score = Column(Float, nullable=True)
    post_hour = Column(Integer, nullable=True)
    post_day = Column(Integer, nullable=True)
    post_dayofweek = Column(Integer, nullable=True)
    post_month = Column(Integer, nullable=True)
    post_quarter = Column(Integer, nullable=True)
    is_weekend = Column(Integer, nullable=True)
    is_short_form = Column(Integer, nullable=True)
    is_video = Column(Integer, nullable=True)
    is_image = Column(Integer, nullable=True)
    is_carousel = Column(Integer, nullable=True)
    log1p_views = Column(Float, nullable=True)
    log1p_likes = Column(Float, nullable=True)
    log1p_comments = Column(Float, nullable=True)
    log1p_shares = Column(Float, nullable=True)
    log1p_saves = Column(Float, nullable=True)
    views_percentile = Column(Float, nullable=True)
    engagement_rate_percentile = Column(Float, nullable=True)
    engagement_per_hour = Column(Float, nullable=True)
    likes_per_hour = Column(Float, nullable=True)
    views_per_hour = Column(Float, nullable=True)
    comment_like_ratio = Column(Float, nullable=True)
    share_like_ratio = Column(Float, nullable=True)
    save_like_ratio = Column(Float, nullable=True)
    share_comment_ratio = Column(Float, nullable=True)
    word_count = Column(Integer, nullable=True)
    average_word_length = Column(Float, nullable=True)
    caption_length = Column(Integer, nullable=True)
    hashtag_count = Column(Integer, nullable=True)
    unique_hashtag_count = Column(Integer, nullable=True)
    posted_at = Column(DateTime, nullable=True)
    url = Column(String, nullable=True)
    content = Column(String, nullable=True)
    category = Column(String, nullable=True)
    content_type = Column(String, nullable=True)


# ---------------------------------------------------------------------
# Fact tables
# ---------------------------------------------------------------------
class FactPost(Base):
    __tablename__ = "fact_post"
    post_key = Column(Integer, primary_key=True, autoincrement=True)
    canonical_id = Column(String, nullable=False, unique=True)
    platform_key = Column(
        Integer, ForeignKey("dim_platform.platform_key"), nullable=False
    )
    category_key = Column(
        Integer, ForeignKey("dim_category.category_key"), nullable=False
    )
    content_type_key = Column(
        Integer, ForeignKey("dim_content_type.content_type_key"), nullable=False
    )
    date_key = Column(Integer, ForeignKey("dim_date.date_key"), nullable=False)
    platform_post_id = Column(String, nullable=False)  # business key retained
    run_id = Column(String, ForeignKey("etl_run.run_id"), nullable=False)
    views = Column(Float, nullable=True)
    likes = Column(Float, nullable=True)
    comments = Column(Float, nullable=True)
    shares = Column(Float, nullable=True)
    saves = Column(Float, nullable=True)
    watch_time_minutes = Column(Float, nullable=True)
    retention_rate = Column(Float, nullable=True)
    followers_gained = Column(Float, nullable=True)
    engagement_rate = Column(Float, nullable=True)
    like_ratio = Column(Float, nullable=True)
    comment_ratio = Column(Float, nullable=True)
    share_ratio = Column(Float, nullable=True)
    save_ratio = Column(Float, nullable=True)
    follower_conversion_rate = Column(Float, nullable=True)
    audience_interaction_score = Column(Float, nullable=True)
    creator_growth_score = Column(Float, nullable=True)
    content_quality_score = Column(Float, nullable=True)
    post_hour = Column(Integer, nullable=True)
    post_day = Column(Integer, nullable=True)
    post_dayofweek = Column(Integer, nullable=True)
    post_month = Column(Integer, nullable=True)
    post_quarter = Column(Integer, nullable=True)
    is_weekend = Column(Integer, nullable=True)
    is_short_form = Column(Integer, nullable=True)
    is_video = Column(Integer, nullable=True)
    is_image = Column(Integer, nullable=True)
    is_carousel = Column(Integer, nullable=True)
    log1p_views = Column(Float, nullable=True)
    log1p_likes = Column(Float, nullable=True)
    log1p_comments = Column(Float, nullable=True)
    log1p_shares = Column(Float, nullable=True)
    log1p_saves = Column(Float, nullable=True)
    views_percentile = Column(Float, nullable=True)
    engagement_rate_percentile = Column(Float, nullable=True)
    engagement_per_hour = Column(Float, nullable=True)
    likes_per_hour = Column(Float, nullable=True)
    views_per_hour = Column(Float, nullable=True)
    comment_like_ratio = Column(Float, nullable=True)
    share_like_ratio = Column(Float, nullable=True)
    save_like_ratio = Column(Float, nullable=True)
    share_comment_ratio = Column(Float, nullable=True)
    word_count = Column(Integer, nullable=True)
    average_word_length = Column(Float, nullable=True)
    caption_length = Column(Integer, nullable=True)
    hashtag_count = Column(Integer, nullable=True)
    unique_hashtag_count = Column(Integer, nullable=True)
    posted_at = Column(DateTime, nullable=True)
    url = Column(String, nullable=True)
    content = Column(String, nullable=True)


class FactComment(Base):
    __tablename__ = "fact_comment"
    comment_key = Column(Integer, primary_key=True, autoincrement=True)
    # Placeholder – add columns when comment data becomes available.


# ---------------------------------------------------------------------
# Audit & metrics tables
# ---------------------------------------------------------------------
class IngestionLog(Base):
    __tablename__ = "ingestion_log"
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("etl_run.run_id"), nullable=False)
    table_name = Column(String, nullable=False)
    status = Column(String, nullable=False)  # e.g., "inserted", "updated", "failed"
    loaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    details = Column(JSON, nullable=True)


class StageMetrics(Base):
    __tablename__ = "stage_metrics"
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String, ForeignKey("etl_run.run_id"), nullable=False)
    stage_name = Column(String, nullable=False)
    metrics = Column(JSON, nullable=False)  # arbitrary key/value metrics
    recorded_at = Column(DateTime, default=datetime.utcnow, nullable=False)


__all__ = [
    "Base",
    "ETLRun",
    "DimPlatform",
    "DimCategory",
    "DimContentType",
    "DimDate",
    "StagingPost",
    "FactPost",
    "FactComment",
    "IngestionLog",
    "StageMetrics",
]
