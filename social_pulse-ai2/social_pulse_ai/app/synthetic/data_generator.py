# __init__.py
"""Synthetic data generator for SocialPulse AI."""

import uuid
import random
import datetime
import numpy as np
from typing import List, Dict, Any


class SyntheticDataGenerator:
    """Centralized generator producing realistic mock data for supported platforms.
    All distributions are deterministic via a fixed random seed for reproducibility.
    """

    def __init__(self):
        # Fixed seed ensures repeatable synthetic datasets across runs
        np.random.seed(12345)
        random.seed(12345)
        self.topics = [
            "Mental Health",
            "Career",
            "Relationships",
            "Fitness",
            "Productivity",
            "Finance",
            "Education",
            "Technology",
        ]
        self.content_types = {
            "youtube": ["video", "short"],
            "instagram": ["reel", "image", "carousel"],
            "csv": [],  # CSV uploader will just pass through
        }

    def _random_timestamp(self) -> str:
        days_ago = random.randint(0, 730)
        dt = datetime.datetime.utcnow() - datetime.timedelta(
            days=days_ago, hours=random.randint(0, 23)
        )
        return dt.isoformat() + "Z"

    def generate(self, platform: str, limit: int = 100) -> List[Dict[str, Any]]:
        platform = platform.lower()
        if platform not in self.content_types:
            raise ValueError(
                f"Unsupported platform for synthetic generation: {platform}"
            )
        records = []
        for i in range(limit):
            post_id = f"{platform[:2].upper()}_{uuid.uuid4().hex[:12]}"
            topic = random.choice(self.topics)
            ctype = (
                random.choice(self.content_types[platform])
                if self.content_types[platform]
                else "unknown"
            )
            views = int(np.random.lognormal(mean=9.5, sigma=1.5))
            views = max(50, min(views, 2_000_000))
            like_ratio = random.uniform(0.02, 0.1)
            comment_ratio = random.uniform(0.003, 0.02)
            share_ratio = random.uniform(0.002, 0.015)
            likes = int(views * like_ratio)
            comments = int(views * comment_ratio)
            shares = int(views * share_ratio)
            saves = (
                int(views * random.uniform(0.01, 0.08))
                if platform == "instagram"
                else 0
            )
            watch_time_minutes = float(np.random.uniform(0.5, 10.0))
            retention_rate = round(random.uniform(0.3, 0.9), 3)
            followers_gained = int(views * random.uniform(0.001, 0.008))
            caption = f"Synthetic {platform} post about {topic} #{i}"
            hashtags = f"#{topic.lower().replace(' ', '')},#{platform}"
            record = {
                "post_id": post_id,
                "platform": platform,
                "topic": topic,
                "content_type": ctype,
                "posted_at": self._random_timestamp(),
                "title": caption[:200],
                "url": f"https://{platform}.com/{post_id.lower()}",
                "views": views,
                "likes": likes,
                "comments": comments,
                "shares": shares,
                "saves": saves,
                "watch_time_minutes": watch_time_minutes,
                "retention_rate": retention_rate,
                "followers_gained": followers_gained,
                "caption_length": len(caption),
                "hashtags": hashtags,
                "engagement_rate": round(
                    (likes + comments + shares + saves) / max(1, views), 4
                ),
                "viral_score": round(np.random.lognormal(mean=1.0, sigma=0.5), 2),
                "language": "en",
                "region": "global",
                "sentiment_score": round(random.uniform(-1, 1), 3),
                "media_duration": round(random.uniform(0.5, 30.0), 2),
                "thumbnail_url": f"https://{platform}.com/thumb/{post_id.lower()}.jpg",
                "source": "synthetic",
                "raw_payload": {},
            }
            records.append(record)
        return records
