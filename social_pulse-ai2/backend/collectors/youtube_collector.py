"""
SocialPulse AI - YouTube Data Collector

Collects video performance metrics from YouTube Data API v3.
Falls back to mock mode for development without API credentials.

Business Purpose:
    Tracks video-level KPIs (views, watch time, retention, likes,
    comments, shares) to feed the virality prediction model and
    identify top-performing content patterns.
"""

import logging
from social_pulse_ai.services.synthetic_data_generator import SyntheticDataGenerator
import pandas as pd
import requests
from typing import Any

from backend.config import settings
from backend.collectors.base_collector import BaseCollector

logger = logging.getLogger(__name__)


class YouTubeCollector(BaseCollector):
    """Collector for YouTube video analytics."""

    def __init__(self, mock_mode: bool = True) -> None:
        super().__init__(platform="youtube", mock_mode=mock_mode)
        self.api_key = settings.youtube.api_key
        self.channel_id = settings.youtube.channel_id

        # If API keys are missing, force mock mode
        if not self.api_key or not self.channel_id:
            logger.info("YouTube API credentials missing. Running in MOCK/DEMO mode.")
            self.mock_mode = True

    def collect(self, limit: int = 100) -> list[dict[str, Any]]:
        """Collect raw YouTube video statistics.

        Args:
            limit: Number of videos to collect.

        Returns:
            list[dict]: List of raw video objects.
        """
        if self.mock_mode:
            return self._collect_mock(limit)
        else:
            return self._collect_api(limit)

    def _collect_mock(self, limit: int) -> list[dict[str, Any]]:
        """Generate realistic mock YouTube data using the central synthetic data generator."""
        logger.info(
            f"Generating {limit} mock YouTube videos via SyntheticDataGenerator..."
        )
        generator = SyntheticDataGenerator()
        youtube_posts = []
        # Keep generating until we have enough YouTube posts
        while len(youtube_posts) < limit:
            # Request a larger batch to ensure enough YouTube posts
            batch_size = max(limit * 5, 20)
            posts, _ = generator.generate(post_count=batch_size, comment_target=0)
            for p in posts:
                if p.get("platform") == "youtube":
                    # Map synthetic record to collector schema
                    mapped = {
                        "post_id": p.get("platform_post_id"),
                        "platform": p.get("platform"),
                        "topic": p.get("category"),
                        "content_type": p.get("content_type"),
                        "posted_at": p.get("posted_at"),
                        "title": p.get("content")[:200] if p.get("content") else "",
                        "url": p.get("url"),
                        "views": p["metrics"]["views"],
                        "likes": p["metrics"]["likes"],
                        "comments": p["metrics"]["comments"],
                        "shares": p["metrics"]["shares"],
                        "saves": p["metrics"]["saves"],
                        "watch_time_minutes": p["metrics"]["watch_time"],
                        "retention_rate": p["metrics"]["retention_rate"],
                        "followers_gained": p["metrics"]["new_followers"],
                        "caption_length": len(p.get("content", "")),
                        "hashtags": p.get("hashtags", ""),
                    }
                    youtube_posts.append(mapped)
                    if len(youtube_posts) >= limit:
                        break
        return youtube_posts[:limit]

    def _collect_api(self, limit: int) -> list[dict[str, Any]]:
        """Call real YouTube Data API v3 to fetch upload video statistics."""
        logger.info(f"Calling YouTube API for channel: {self.channel_id}...")

        # 1. Fetch channel's uploads playlist ID
        channel_url = "https://www.googleapis.com/youtube/v3/channels"
        params = {"part": "contentDetails", "id": self.channel_id, "key": self.api_key}

        response = self._retry_request(requests.get, channel_url, params=params)
        response.raise_for_status()
        data = response.json()

        if not data.get("items"):
            logger.error("No channel found for the provided channel ID.")
            return []

        uploads_playlist_id = data["items"][0]["contentDetails"]["relatedPlaylists"][
            "uploads"
        ]

        # 2. Get videos in uploads playlist
        playlist_url = "https://www.googleapis.com/youtube/v3/playlistItems"
        video_ids = []
        next_page_token = None

        while len(video_ids) < limit:
            playlist_params = {
                "part": "contentDetails,snippet",
                "playlistId": uploads_playlist_id,
                "maxResults": min(50, limit - len(video_ids)),
                "key": self.api_key,
                "pageToken": next_page_token,
            }
            res = self._retry_request(
                requests.get, playlist_url, params=playlist_params
            )
            res.raise_for_status()
            res_data = res.json()

            items = res_data.get("items", [])
            if not items:
                break

            for item in items:
                video_ids.append(item["contentDetails"]["videoId"])

            next_page_token = res_data.get("nextPageToken")
            if not next_page_token:
                break

        # 3. Get detailed stats for all videos
        if not video_ids:
            return []

        videos_url = "https://www.googleapis.com/youtube/v3/videos"
        raw_videos = []

        # Batch requests in chunks of 50
        for i in range(0, len(video_ids), 50):
            batch_ids = video_ids[i : i + 50]
            video_params = {
                "part": "snippet,statistics,contentDetails",
                "id": ",".join(batch_ids),
                "key": self.api_key,
            }
            res = self._retry_request(requests.get, videos_url, params=video_params)
            res.raise_for_status()
            res_data = res.json()
            raw_videos.extend(res_data.get("items", []))

        # Transform raw API response to matches
        formatted_raw = []
        for item in raw_videos:
            snippet = item.get("snippet", {})
            stats = item.get("statistics", {})
            details = item.get("contentDetails", {})

            # Map YT duration (e.g. PT5M30S) to minutes
            duration_str = details.get("duration", "PT0S")
            watch_time_minutes = self._parse_duration_to_minutes(duration_str)

            # Identify content type by duration (under 60 seconds = Short)
            content_type = "short" if watch_time_minutes <= 1.0 else "video"

            # Gather statistics safely
            views = int(stats.get("viewCount", 0))
            likes = int(stats.get("likeCount", 0))
            comments = int(stats.get("commentCount", 0))

            formatted_raw.append(
                {
                    "post_id": f"YT_{item.get('id')}",
                    "platform": "youtube",
                    "topic": "Uncategorized",  # Standard default, categorized in NLP
                    "content_type": content_type,
                    "posted_at": snippet.get("publishedAt"),
                    "title": snippet.get("title"),
                    "url": f"https://youtube.com/watch?v={item.get('id')}",
                    "views": views,
                    "likes": likes,
                    "comments": comments,
                    "shares": 0,  # YouTube API does not return share count publicly
                    "saves": 0,
                    "watch_time_minutes": watch_time_minutes
                    * views
                    * 0.45,  # Estimated total watch time
                    "retention_rate": 0.45,  # Estimated baseline retention
                    "followers_gained": int(views * 0.002),  # Estimated follower gain
                    "caption_length": len(snippet.get("description", "")),
                    "hashtags": ",".join(
                        [f"#{t}" for t in snippet.get("tags", [])[:5]]
                    ),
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

    def _parse_duration_to_minutes(self, duration_str: str) -> float:
        """Parse ISO 8601 duration (e.g., PT1H2M10S) to minutes."""
        import re

        hours = re.search(r"(\d+)H", duration_str)
        minutes = re.search(r"(\d+)M", duration_str)
        seconds = re.search(r"(\d+)S", duration_str)

        h = int(hours.group(1)) if hours else 0
        m = int(minutes.group(1)) if minutes else 0
        s = int(seconds.group(1)) if seconds else 0

        return float((h * 60) + m + (s / 60.0))
