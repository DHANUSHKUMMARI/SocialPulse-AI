"""
SocialPulse AI - Instagram Data Collector

Collects profile and media performance metrics from Instagram Graph API.
Falls back to mock mode for development without API credentials.

Business Purpose:
    Tracks Instagram-specific performance metrics (saves, reach, impressions,
    DM shares) which are highly correlated with algorithmic promotion.
    Feed downstream analytics and A/B content testing frameworks.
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


class InstagramCollector(BaseCollector):
    """Collector for Instagram Graph API analytics."""

    def __init__(self, mock_mode: bool = True) -> None:
        super().__init__(platform="instagram", mock_mode=mock_mode)
        self.access_token = settings.instagram.access_token
        self.account_id = settings.instagram.account_id

        # If API keys are missing, force mock mode
        if not self.access_token or not self.account_id:
            logger.info("Instagram API credentials missing. Running in MOCK/DEMO mode.")
            self.mock_mode = True

    def collect(self, limit: int = 100) -> list[dict[str, Any]]:
        """Collect Instagram media statistics.

        Args:
            limit: Number of media items to collect.

        Returns:
            list[dict]: List of raw Instagram media objects.
        """
        if self.mock_mode:
            return self._collect_mock(limit)
        else:
            return self._collect_api(limit)

    def _collect_mock(self, limit: int) -> list[dict[str, Any]]:
        """Generate realistic mock Instagram data."""
        logger.info(f"Generating {limit} mock Instagram posts...")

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
        content_types = ["reel", "image", "carousel"]

        # Seed generator for reproducibility
        np.random.seed(43)

        raw_data = []
        for i in range(limit):
            post_id = f"IG_{uuid.uuid4().hex[:12]}"
            topic = np.random.choice(topics)
            content_type = np.random.choice(content_types, p=[0.5, 0.3, 0.2])

            # Formulate views (reels) or impressions (image/carousel) using lognormal distribution
            if content_type == "reel":
                views = int(np.random.lognormal(mean=9.5, sigma=1.4))
                views = max(200, min(views, 1200000))  # Range: 200 to 1.2M
            elif content_type == "carousel":
                views = int(np.random.lognormal(mean=8.6, sigma=1.1))
                views = max(100, min(views, 400000))
            else:  # image
                views = int(np.random.lognormal(mean=8.2, sigma=1.0))
                views = max(50, min(views, 200000))

            # Engagement ratios
            like_ratio = np.random.uniform(0.03, 0.10)  # 3% to 10% of views
            comment_ratio = np.random.uniform(0.003, 0.015)  # 0.3% to 1.5% of views

            # Instagram-specific power features (Saves and Shares are weighted heavily in the algorithm)
            if content_type == "reel":
                save_ratio = np.random.uniform(0.02, 0.12)  # Highly saved
                share_ratio = np.random.uniform(0.01, 0.08)  # Reels are highly shared
            elif content_type == "carousel":
                save_ratio = np.random.uniform(
                    0.04, 0.15
                )  # Carousels get the highest saves
                share_ratio = np.random.uniform(0.005, 0.03)
            else:  # image
                save_ratio = np.random.uniform(0.01, 0.05)
                share_ratio = np.random.uniform(0.002, 0.02)

            likes = int(views * like_ratio)
            comments = int(views * comment_ratio)
            saves = int(views * save_ratio)
            shares = int(views * share_ratio)

            # Retention & Watch time (mainly for reels)
            if content_type == "reel":
                retention_rate = np.random.uniform(0.40, 0.90)
                watch_time_minutes = float(np.random.uniform(0.1, 0.5) * retention_rate)
            else:
                retention_rate = 0.0
                watch_time_minutes = 0.0

            # Followers gained
            followers_gained = int(views * np.random.uniform(0.0005, 0.004))

            # Temporal features (last 2 years)
            days_ago = np.random.randint(0, 730)
            posted_at = datetime.utcnow() - timedelta(
                days=days_ago, hours=np.random.randint(0, 24)
            )

            # Caption and hashtags
            caption = f"Here is my perspective on {topic}! What do you think? {i}"
            url = f"https://instagram.com/p/{post_id[3:]}"

            raw_data.append(
                {
                    "post_id": post_id,
                    "platform": "instagram",
                    "topic": topic,
                    "content_type": content_type,
                    "posted_at": posted_at.isoformat() + "Z",
                    "title": caption[:200],  # Instagram uses caption as title
                    "url": url,
                    "views": views,  # Views / Impressions
                    "likes": likes,
                    "comments": comments,
                    "shares": shares,  # DM Shares
                    "saves": saves,  # Saves
                    "watch_time_minutes": watch_time_minutes,
                    "retention_rate": retention_rate,
                    "followers_gained": followers_gained,
                    "caption_length": len(caption),
                    "hashtags": f"#{topic.lower().replace(' ', '')},#instagram,#aesthetic",
                }
            )

        return raw_data

    def _collect_api(self, limit: int) -> list[dict[str, Any]]:
        """Call real Instagram Graph API to fetch media analytics."""
        logger.info(f"Calling Instagram API for account: {self.account_id}...")

        # 1. Fetch user's media list
        media_url = f"https://graph.facebook.com/v18.0/{self.account_id}/media"
        params = {
            "fields": "id,caption,media_type,permalink,timestamp,like_count,comments_count",
            "access_token": self.access_token,
            "limit": min(100, limit),
        }

        raw_media = []
        next_url = media_url

        # Handle pagination to reach limit
        while next_url and len(raw_media) < limit:
            # First request uses params, subsequent paginations use next_url directly
            if next_url == media_url:
                response = self._retry_request(requests.get, next_url, params=params)
            else:
                response = self._retry_request(requests.get, next_url)

            response.raise_for_status()
            data = response.json()
            items = data.get("data", [])
            if not items:
                break

            raw_media.extend(items)
            next_url = data.get("paging", {}).get("next")

        # Truncate to limit
        raw_media = raw_media[:limit]

        # 2. Query insights for each media item to get impressions, reach, saves, video_views
        formatted_raw = []
        for item in raw_media:
            media_id = item.get("id")
            media_type = item.get("media_type")

            # Map Instagram types to our unified content types
            content_type = "image"
            if media_type == "VIDEO":
                content_type = "reel"
            elif media_type == "CAROUSEL_ALBUM":
                content_type = "carousel"

            # Get likes and comments from node directly
            likes = int(item.get("like_count", 0))
            comments = int(item.get("comments_count", 0))

            # Default metrics
            views = likes * 15  # Fallback approximation if insights fail
            saves = int(likes * 0.15)
            shares = int(likes * 0.05)

            # Fetch deeper insights (requires additional token permissions)
            insights_url = f"https://graph.facebook.com/v18.0/{media_id}/insights"

            # Metrics differ based on media type
            if content_type == "reel":
                metric_names = "play_count,shares,saves"
            else:
                metric_names = "impressions,saves"

            insight_params = {"metric": metric_names, "access_token": self.access_token}

            try:
                insight_res = self._retry_request(
                    requests.get, insights_url, params=insight_params
                )
                if insight_res.status_code == 200:
                    insight_data = insight_res.json().get("data", [])
                    for metric_obj in insight_data:
                        name = metric_obj.get("name")
                        value = metric_obj.get("values", [{}])[0].get("value", 0)

                        if name in ["play_count", "impressions"]:
                            views = int(value)
                        elif name == "saves":
                            saves = int(value)
                        elif name == "shares":
                            shares = int(value)
            except Exception as e:
                logger.warning(
                    f"Failed to fetch insights for media {media_id}: {e}. Using estimated fallbacks."
                )

            caption = item.get("caption", "")

            # Extract hashtags
            hashtags_list = [word for word in caption.split() if word.startswith("#")]
            hashtags_str = ",".join(hashtags_list) if hashtags_list else "instagram"

            formatted_raw.append(
                {
                    "post_id": f"IG_{media_id}",
                    "platform": "instagram",
                    "topic": "Uncategorized",
                    "content_type": content_type,
                    "posted_at": item.get("timestamp"),
                    "title": caption[:200] if caption else "Instagram Post",
                    "url": item.get("permalink"),
                    "views": views,
                    "likes": likes,
                    "comments": comments,
                    "shares": shares,
                    "saves": saves,
                    "watch_time_minutes": (
                        float(views * 0.15) if content_type == "reel" else 0.0
                    ),
                    "retention_rate": 0.50 if content_type == "reel" else 0.0,
                    "followers_gained": int(views * 0.001),
                    "caption_length": len(caption) if caption else 0,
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
