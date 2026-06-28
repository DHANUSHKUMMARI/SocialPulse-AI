"""
SocialPulse AI - Database Models

Defines the SQLAlchemy ORM models representing the database schema.
Includes relationships, indexes, constraints, and helper methods.

Business Purpose:
    Provides a structured, type-safe Python interface to the database.
    Allows easy querying, loading, and updates of posts, metrics,
    comments, ingestion runs, and trend predictions across the app.
"""

from sqlalchemy import (
    Column,
    String,
    Integer,
    BigInteger,
    Float,
    DateTime,
    Date,
    Boolean,
    ForeignKey,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from backend.database.connection import Base


class Post(Base):
    """Represents a social media post/video across any platform."""

    __tablename__ = "posts"

    post_id = Column(String(128), primary_key=True)
    platform = Column(
        String(32), nullable=False, index=True
    )  # youtube, instagram, tiktok
    topic = Column(
        String(256), nullable=True, index=True
    )  # Mental Health, Career, etc.
    content_type = Column(
        String(32), nullable=True
    )  # video, short, reel, image, carousel
    posted_at = Column(DateTime(timezone=True), nullable=False, index=True)
    title = Column(Text, nullable=True)  # Title or caption
    url = Column(Text, nullable=True)
    hashtags = Column(Text, nullable=True)  # Comma-separated
    caption_length = Column(Integer, nullable=True)
    posting_hour = Column(Integer, nullable=True)  # 0-23
    posting_day_of_week = Column(String(16), nullable=True)  # Monday, Tuesday, etc.

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    metrics = relationship(
        "EngagementMetric", back_populates="post", cascade="all, delete-orphan"
    )
    comments = relationship(
        "Comment", back_populates="post", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Post(post_id='{self.post_id}', platform='{self.platform}', topic='{self.topic}')>"

    def to_dict(self) -> dict:
        """Convert ORM object to dictionary."""
        return {
            "post_id": self.post_id,
            "platform": self.platform,
            "topic": self.topic,
            "content_type": self.content_type,
            "posted_at": self.posted_at.isoformat() if self.posted_at else None,
            "title": self.title,
            "url": self.url,
            "hashtags": self.hashtags,
            "caption_length": self.caption_length,
            "posting_hour": self.posting_hour,
            "posting_day_of_week": self.posting_day_of_week,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class EngagementMetric(Base):
    """Represents a performance snapshot of a post on a specific date."""

    __tablename__ = "engagement_metrics"

    metric_id = Column(Integer, primary_key=True, autoincrement=True)
    post_id = Column(
        String(128),
        ForeignKey("posts.post_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    snapshot_date = Column(Date, nullable=False, index=True)

    views = Column(BigInteger, default=0)
    likes = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    saves = Column(Integer, default=0)

    watch_time_minutes = Column(Float, default=0.0)
    retention_rate = Column(Float, default=0.0)
    followers_gained = Column(Integer, default=0)

    # Computed features
    engagement_rate = Column(Float, default=0.0)
    viral_score = Column(Float, default=0.0)

    # Unique constraint: only one performance record per post per day
    __table_args__ = (
        UniqueConstraint("post_id", "snapshot_date", name="uq_post_snapshot"),
    )

    # Relationships
    post = relationship("Post", back_populates="metrics")

    def __repr__(self) -> str:
        return f"<EngagementMetric(post_id='{self.post_id}', date='{self.snapshot_date}', views={self.views})>"

    def to_dict(self) -> dict:
        """Convert ORM object to dictionary."""
        return {
            "metric_id": self.metric_id,
            "post_id": self.post_id,
            "snapshot_date": (
                self.snapshot_date.isoformat() if self.snapshot_date else None
            ),
            "views": self.views,
            "likes": self.likes,
            "comments": self.comments,
            "shares": self.shares,
            "saves": self.saves,
            "watch_time_minutes": self.watch_time_minutes,
            "retention_rate": self.retention_rate,
            "followers_gained": self.followers_gained,
            "engagement_rate": self.engagement_rate,
            "viral_score": self.viral_score,
        }


class Comment(Base):
    """Represents an audience comment on a post for NLP and sentiment tracking."""

    __tablename__ = "comments"

    comment_id = Column(String(128), primary_key=True)
    post_id = Column(
        String(128),
        ForeignKey("posts.post_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    platform = Column(String(32), nullable=False)
    comment_text = Column(Text, nullable=False)
    comment_date = Column(DateTime(timezone=True), nullable=True)
    likes = Column(Integer, default=0)

    # NLP and emotion detection outputs (populated by downstream modules)
    sentiment = Column(
        String(32), nullable=True, index=True
    )  # Highly Positive, Positive, Neutral, Negative, Confused
    emotion = Column(
        String(32), nullable=True, index=True
    )  # Joy, Fear, Anger, Sadness, Hope, etc.
    processed = Column(Boolean, default=False, index=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    post = relationship("Post", back_populates="comments")

    def __repr__(self) -> str:
        return f"<Comment(comment_id='{self.comment_id}', post_id='{self.post_id}', sentiment='{self.sentiment}')>"

    def to_dict(self) -> dict:
        """Convert ORM object to dictionary."""
        return {
            "comment_id": self.comment_id,
            "post_id": self.post_id,
            "platform": self.platform,
            "comment_text": self.comment_text,
            "comment_date": (
                self.comment_date.isoformat() if self.comment_date else None
            ),
            "likes": self.likes,
            "sentiment": self.sentiment,
            "emotion": self.emotion,
            "processed": self.processed,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class IngestionLog(Base):
    """Tracks historical executions and health of the ETL pipeline."""

    __tablename__ = "ingestion_logs"

    log_id = Column(Integer, primary_key=True, autoincrement=True)
    platform = Column(String(32), nullable=False, index=True)
    run_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    status = Column(String(16), nullable=False)  # success, partial, failed
    records_ingested = Column(Integer, default=0)
    records_failed = Column(Integer, default=0)
    records_skipped = Column(Integer, default=0)
    duration_seconds = Column(Float, default=0.0)
    error_message = Column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<IngestionLog(log_id={self.log_id}, platform='{self.platform}', status='{self.status}')>"

    def to_dict(self) -> dict:
        """Convert ORM object to dictionary."""
        return {
            "log_id": self.log_id,
            "platform": self.platform,
            "run_at": self.run_at.isoformat() if self.run_at else None,
            "status": self.status,
            "records_ingested": self.records_ingested,
            "records_failed": self.records_failed,
            "records_skipped": self.records_skipped,
            "duration_seconds": self.duration_seconds,
            "error_message": self.error_message,
        }


class Trend(Base):
    """Stores emerging topics and keywords forecasted or scraped."""

    __tablename__ = "trends"

    trend_id = Column(Integer, primary_key=True, autoincrement=True)
    topic = Column(String(256), nullable=False, index=True)
    platform = Column(String(32), nullable=True)  # youtube, instagram, google_trends
    trend_date = Column(Date, nullable=False, index=True)
    score = Column(Float, default=0.0)  # Relative interest (0-100)
    source = Column(String(64), nullable=True)  # google_trends, youtube_trending, etc.
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        return f"<Trend(topic='{self.topic}', date='{self.trend_date}', score={self.score})>"

    def to_dict(self) -> dict:
        """Convert ORM object to dictionary."""
        return {
            "trend_id": self.trend_id,
            "topic": self.topic,
            "platform": self.platform,
            "trend_date": self.trend_date.isoformat() if self.trend_date else None,
            "score": self.score,
            "source": self.source,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
