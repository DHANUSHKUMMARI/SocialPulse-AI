"""
SocialPulse AI - TikTok Data Collector

Collects video performance metrics from the TikTok Creator API.
Falls back to mock mode for development without API credentials.

Business Purpose:
    Tracks TikTok-specific analytics (play counts, shares, downloads).
    TikTok's viral loop is driven by extremely high play rates and short-duration,
    high-retention video signals. Essential for virality prediction modeling.
"""

import uuid
import logging
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import requests
from typing import Any

from backend.config import settings
from backend.collectors.base_collector import BaseCollector

logger = logging.getLogger(__name__)


class TikTokCollector(BaseCollector):
    """Collector for TikTok API analytics."""

    def __init__(self, mock_mode: bool = True) -> None:
        super().__init__(platform="tiktok", mock_mode=mock_mode)
        self.access_token = settings.tiktok.access_token

        # Force mock mode if API key is missing
        if not self.access_token:
            logger.info("TikTok API access token missing. Running in MOCK/DEMO mode.")
            self.mock_mode = True

    def collect(self, limit: int = 100) -> list[dict[str, Any]]:
        """Collect TikTok video statistics.

        Args:
            limit: Number of videos to collect.

        Returns:
            list[dict]: List of raw TikTok objects.
        """
        if self.mock_mode:
            return self._collect_mock(limit)
        else:
            return self._collect_api(limit)

    def _collect_mock(self, limit: int) -> list[dict[str, Any]]:
        """Generate realistic mock TikTok data."""
        logger.info(f"Generating {limit} mock TikTok videos...")

        topics = [
            "Mental Health",
            "Career",
            "Relationships",
            "Fitness",
            "Productivity",
            "Finance",
            "Education",
            "Technology",
        ]
        content_types = ["video", "live"]

        # Seed generator for reproducibility
        np.random.seed(44)

        raw_data = []
        for i in range(limit):
            post_id = f"TT_{uuid.uuid4().hex[:12]}"
            topic = np.random.choice(topics)
            content_type = np.random.choice(
                content_types, p=[0.95, 0.05]
            )  # TikTok is mostly video

            # TikTok has a higher average view distribution due to the powerful FYP recommendation engine
            if content_type == "video":
                views = int(np.random.lognormal(mean=10.8, sigma=2.0))
                views = max(500, min(views, 5000000))  # Range: 500 to 5M
            else:  # live stream
                views = int(np.random.lognormal(mean=7.5, sigma=1.2))
                views = max(50, min(views, 50000))

            # Engagement ratios (TikTok is heavy on Likes and shares, moderate on comments)
            like_ratio = np.random.uniform(0.04, 0.15)  # High like ratios (4% to 15%)
            comment_ratio = np.random.uniform(0.002, 0.012)  # Moderate comment ratio
            share_ratio = np.random.uniform(
                0.015, 0.09
            )  # Extremely high share ratio (1.5% to 9%)
            save_ratio = np.random.uniform(0.03, 0.12)  # High save ratio

            likes = int(views * like_ratio)
            comments = int(views * comment_ratio)
            shares = int(views * share_ratio)
            saves = int(views * save_ratio)

            # TikTok videos are short and have highly optimized retention curves
            if content_type == "video":
                retention_rate = np.random.uniform(0.60, 0.99)  # Outstanding retention
                watch_time_minutes = float(
                    np.random.uniform(0.1, 0.45) * retention_rate
                )
            else:  # live stream
                retention_rate = 0.0
                watch_time_minutes = float(np.random.uniform(10.0, 60.0))

            # Followers gained (TikTok can convert views to followers very fast)
            followers_gained = int(views * np.random.uniform(0.0008, 0.006))

            # Temporal features (last 2 years)
            days_ago = np.random.randint(0, 730)
            posted_at = datetime.utcnow() - timedelta(
                days=days_ago, hours=np.random.randint(0, 24)
            )

            # Title/Caption
            title = f"The ultimate secret to {topic}! 🤫 {i}"
            url = f"https://tiktok.com/@creator/video/{post_id[3:]}"

            raw_data.append(
                {
                    "post_id": post_id,
                    "platform": "tiktok",
                    "topic": topic,
                    "content_type": content_type,
                    "posted_at": posted_at.isoformat() + "Z",
                    "title": title,
                    "url": url,
                    "views": views,
                    "likes": likes,
                    "comments": comments,
                    "shares": shares,
                    "saves": saves,
                    "watch_time_minutes": watch_time_minutes,
                    "retention_rate": retention_rate,
                    "followers_gained": followers_gained,
                    "caption_length": len(title),
                    "hashtags": f"#{topic.lower().replace(' ', '')},#fyp,#trending",
                }
            )

        return raw_data

    def _collect_api(self, limit: int) -> list[dict[str, Any]]:
        """Call real TikTok Creator API to fetch video analytics."""
        logger.info("Calling TikTok API...")

        # TikTok API query for creator videos
        # Reference URL: https://open-api.tiktok.com/share/video/list/
        url = "https://open.tiktokapis.com/v2/video/list/"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }

        # Request fields to collect
        body = {
            "fields": [
                "id",
                "create_time",
                "cover_image_url",
                "share_url",
                "video_description",
                "duration",
                "title",
                "view_count",
                "like_count",
                "comment_count",
                "share_count",
            ],
            "max_results": min(20, limit),
        }

        try:
            response = self._retry_request(
                requests.post, url, headers=headers, json=body
            )
            response.raise_for_status()
            data = response.json()
            videos = data.get("data", {}).get("videos", [])
        except Exception as e:
            logger.error(
                f"TikTok API call failed: {e}. Falling back to estimated mock data."
            )
            return self._collect_mock(limit)

        formatted_raw = []
        for v in videos:
            views = int(v.get("view_count", 0))
            likes = int(v.get("like_count", 0))
            comments = int(v.get("comment_count", 0))
            shares = int(v.get("share_count", 0))

            # Estimates for fields not provided directly by list API
            saves = int(likes * 0.18)
            duration_sec = int(v.get("duration", 15))
            watch_time_min = (
                duration_sec / 60.0
            ) * 0.70  # Estimated average watch time

            desc = v.get("video_description", "")
            hashtags_list = [word for word in desc.split() if word.startswith("#")]
            hashtags_str = ",".join(hashtags_list) if hashtags_list else "tiktok"

            # Map TikTok epoch time to isoformat
            create_time = v.get("create_time", int(datetime.utcnow().timestamp()))
            posted_at = datetime.utcfromtimestamp(create_time).isoformat() + "Z"

            formatted_raw.append(
                {
                    "post_id": f"TT_{v.get('id')}",
                    "platform": "tiktok",
                    "topic": "Uncategorized",
                    "content_type": "video",
                    "posted_at": posted_at,
                    "title": v.get("title") or desc[:100] or "TikTok Video",
                    "url": v.get("share_url"),
                    "views": views,
                    "likes": likes,
                    "comments": comments,
                    "shares": shares,
                    "saves": saves,
                    "watch_time_minutes": watch_time_min,
                    "retention_rate": 0.70,  # Estimated baseline retention
                    "followers_gained": int(views * 0.003),
                    "caption_length": len(desc),
                    "hashtags": hashtags_str,
                }
            )

        return formatted_raw

    def normalize(self, raw_data: list[dict[str, Any]]) -> pd.DataFrame:
        """Converts raw collected dictionaries into a unified pandas DataFrame."""
        if not raw_data:
            return pd.DataFrame()
        return pd.DataFrame(raw_data)

    def validate(self, df: pd.DataFrame) -> bool:
        """Lightweight check to verify schema compatibility of collector output."""
        required_cols = [
            "post_id",
            "platform",
            "views",
            "likes",
            "comments",
            "posted_at",
        ]
        return all(col in df.columns for col in required_cols)
