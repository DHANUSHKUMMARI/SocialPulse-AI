# -*- coding: utf-8 -*-
"""Helper functions to move data from StagingPost to FactPost."""

from typing import Tuple, Dict
from dataclasses import dataclass
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from .models import StagingPost, FactPost


@dataclass
class FactRow:
    canonical_id: str
    dimension_key: str
    value: int
    timestamp: str



def _staging_to_fact_dict(
    staging: StagingPost,
    platform_key: int,
    category_key: int,
    content_type_key: int,
    date_key: int,
) -> dict:
    """Convert a StagingPost ORM instance to a dict suitable for FactPost.
    ``platform_key`` etc. are the surrogate keys looked up from dimension maps.
    """
    return {
        "canonical_id": staging.canonical_id,
        "platform_key": platform_key,
        "category_key": category_key,
        "content_type_key": content_type_key,
        "date_key": date_key,
        "platform_post_id": staging.platform_post_id,
        # Copy all engineered numeric columns (many are optional)
        "views": staging.views,
        "likes": staging.likes,
        "comments": staging.comments,
        "shares": staging.shares,
        "saves": staging.saves,
        "watch_time_minutes": staging.watch_time_minutes,
        "retention_rate": staging.retention_rate,
        "followers_gained": staging.followers_gained,
        "engagement_rate": staging.engagement_rate,
        "like_ratio": staging.like_ratio,
        "comment_ratio": staging.comment_ratio,
        "share_ratio": staging.share_ratio,
        "save_ratio": staging.save_ratio,
        "follower_conversion_rate": staging.follower_conversion_rate,
        "audience_interaction_score": staging.audience_interaction_score,
        "creator_growth_score": staging.creator_growth_score,
        "content_quality_score": staging.content_quality_score,
        "post_hour": staging.post_hour,
        "post_day": staging.post_day,
        "post_dayofweek": staging.post_dayofweek,
        "post_month": staging.post_month,
        "post_quarter": staging.post_quarter,
        "is_weekend": staging.is_weekend,
        "is_short_form": staging.is_short_form,
        "is_video": staging.is_video,
        "is_image": staging.is_image,
        "is_carousel": staging.is_carousel,
        "log1p_views": staging.log1p_views,
        "log1p_likes": staging.log1p_likes,
        "log1p_comments": staging.log1p_comments,
        "log1p_shares": staging.log1p_shares,
        "log1p_saves": staging.log1p_saves,
        "views_percentile": staging.views_percentile,
        "engagement_rate_percentile": staging.engagement_rate_percentile,
        "engagement_per_hour": staging.engagement_per_hour,
        "likes_per_hour": staging.likes_per_hour,
        "views_per_hour": staging.views_per_hour,
        "comment_like_ratio": staging.comment_like_ratio,
        "share_like_ratio": staging.share_like_ratio,
        "save_like_ratio": staging.save_like_ratio,
        "share_comment_ratio": staging.share_comment_ratio,
        "word_count": staging.word_count,
        "average_word_length": staging.average_word_length,
        "caption_length": staging.caption_length,
        "hashtag_count": staging.hashtag_count,
        "unique_hashtag_count": staging.unique_hashtag_count,
        "posted_at": staging.posted_at,
        "url": staging.url,
        "content": staging.content,
    }


def load_facts(
    session: Session,
    run_id: str,
    dimension_maps: Tuple[
        Dict[str, int], Dict[str, int], Dict[str, int], Dict[object, int]
    ],
    batch_size: int = 1000,
) -> dict:
    """Load FactPost rows for the given ``run_id``.

    Returns a dictionary with detailed statistics:
    - ``inserted``: number of fact rows successfully inserted
    - ``missing_dimension``: rows skipped due to missing foreign keys
    - ``duplicates``: rows skipped due to duplicate key violations (currently 0)
    - ``validation``: placeholder for validation‑related skips (currently 0)
    """
    platform_map, category_map, ct_map, date_map = dimension_maps
    staging_rows = (
        session.query(StagingPost)
        .filter_by(run_id=run_id)
        .order_by(StagingPost.id)
        .all()
    )
    total_inserted = 0
    missing_dimension = 0
    duplicates = 0
    for s in staging_rows:
        platform_key = platform_map.get(s.platform)
        category_key = category_map.get(s.category)
        content_type_key = ct_map.get(s.content_type)
        date_key = date_map.get(s.posted_at.date() if s.posted_at else None)
        if None in (platform_key, category_key, content_type_key, date_key):
            missing_dimension += 1
            continue
        fact_dict = _staging_to_fact_dict(
            s,
            platform_key=platform_key,
            category_key=category_key,
            content_type_key=content_type_key,
            date_key=date_key,
        )
        fact_dict["run_id"] = run_id
        try:
            session.execute(FactPost.__table__.insert().values(**fact_dict))
            total_inserted += 1
        except IntegrityError:
            duplicates += 1
            session.rollback()
    return {
        "inserted": total_inserted,
        "missing_dimension": missing_dimension,
        "duplicates": duplicates,
        "validation": 0,
    }
