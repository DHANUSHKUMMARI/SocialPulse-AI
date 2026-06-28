"""SQLAlchemy ORM models for SocialPulse AI."""

from sqlalchemy import Column, Integer, BigInteger, String, DateTime, JSON, Float, func
from .connection import Base


class Post(Base):
    __tablename__ = "posts"
    # Surrogate primary key
    id = Column(BigInteger, primary_key=True, autoincrement=True, index=True)
    # Business identifier from platform
    platform_post_id = Column(String, unique=True, nullable=False, index=True)
    platform = Column(
        String(50), nullable=False, index=True
    )  # e.g., youtube, instagram
    content = Column(String, nullable=False)
    posted_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    # Flattened metrics
    views = Column(Integer, nullable=False, default=0)
    likes = Column(Integer, nullable=False, default=0)
    comments = Column(Integer, nullable=False, default=0)
    shares = Column(Integer, nullable=False, default=0)
    saves = Column(Integer, nullable=False, default=0)
    watch_time_minutes = Column(Float, nullable=False, default=0.0)
    retention_rate = Column(Float, nullable=False, default=0.0)
    followers_gained = Column(Integer, nullable=False, default=0)
    # Deprecated JSON metrics column for backward compatibility
    engagement_rate = Column(Float, nullable=False, default=0.0)
    viral_score = Column(Float, nullable=False, default=0.0)
    like_ratio = Column(Float, nullable=False, default=0.0)
    comment_ratio = Column(Float, nullable=False, default=0.0)
    share_ratio = Column(Float, nullable=False, default=0.0)
    save_ratio = Column(Float, nullable=False, default=0.0)
    follower_conversion_rate = Column(Float, nullable=False, default=0.0)
    metrics = Column(JSON, nullable=True)
    # Additional fields can be added later as needed

    def __repr__(self) -> str:
        return f"<Post id={self.id} platform={self.platform}>"
