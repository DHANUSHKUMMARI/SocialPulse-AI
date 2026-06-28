"""YouTube collector implementation.

Collects video statistics from the YouTube Data API, normalizes them to the
unified ``PostSchema`` and stores them via the repository.
"""

# Environment loading moved to YouTubeCollector.__init__


import os
import random
from datetime import datetime
from typing import List, Dict, Any

from dateutil.parser import isoparse

import requests
import time

from .base import AbstractCollector
from ..schemas.post import PostSchema

# Validation moved to PostSchema
# from ..services.validation import validate_records
from ..utils.logger import get_logger

# Environment variables are read lazily in the collector __init__


class YouTubeCollector(AbstractCollector):
    """Collector for YouTube video engagement data.

    The collector reads a list of video IDs from ``YOUTUBE_VIDEO_IDS`` (or can be
    overridden by passing ``video_ids`` to the constructor). It then calls the
    YouTube Data API ``videos`` endpoint to retrieve basic metadata and
    statistics.
    """

    API_ENDPOINT = "https://www.googleapis.com/youtube/v3/videos"
    API_TIMEOUT = 10  # seconds

    def __init__(
        self, repository, video_ids: List[str] | None = None, api_key: str | None = None
    ):
        """Create a YouTubeCollector.

        Args:
            repository: Repository instance used by the base collector.
            video_ids: Optional list of YouTube video IDs. If omitted, IDs are read
                from the ``YOUTUBE_VIDEO_IDS`` environment variable.
            api_key: Optional API key; if omitted the environment variable ``YOUTUBE_API_KEY``
                is used.
        """
        super().__init__(repository)
        self.logger = get_logger("collector.youtube")
        # Resolve API key – argument overrides environment variable
        self.api_key = api_key if api_key is not None else os.getenv('YOUTUBE_API_KEY')
        if not self.api_key:
            raise ValueError(
                "YOUTUBE_API_KEY not found. Please configure it in the .env file."
            )
        # Lazy environment variable access for video IDs allows overrides during tests
        env_ids = (
            os.getenv("YOUTUBE_VIDEO_IDS", "").split(",")
            if os.getenv("YOUTUBE_VIDEO_IDS")
            else []
        )
        self.video_ids = (
            video_ids
            if video_ids is not None
            else [vid.strip() for vid in env_ids if vid.strip()]
        )
        if not self.video_ids:
            self.logger.warning(
                "No YouTube video IDs provided; collector will return empty data."
            )
        # Initialise API client with resolved key
        self.api_client = YouTubeAPIClient(self.api_key, self.logger)

    def collect_raw(self) -> List[Dict[str, Any]]:
        """Fetch raw video data from the YouTube API with retry & quota handling.

        Returns a list of raw item dictionaries as provided by the API.
        """
        if not self.api_key:
            self.logger.error(
                "YouTube API key is missing; ensure it is set via env var or passed to the collector."
            )
            return []
        records: List[Dict[str, Any]] = []
        for i in range(0, len(self.video_ids), 50):
            batch_ids = ",".join(self.video_ids[i : i + 50])
            try:
                batch_items = self.api_client.fetch_videos(batch_ids)
                records.extend(batch_items)
                self.logger.info(
                    f"Fetched {len(batch_items)} YouTube videos (batch {i // 50 + 1})."
                )
            except Exception as exc:
                self.logger.error(f"Failed to fetch batch {i // 50 + 1}: {exc}")
        return records

    def normalize(self, raw_records: List[Dict[str, Any]]) -> List[PostSchema]:
        """Convert raw YouTube items to :class:`PostSchema` instances.

        This method validates data via Pydantic and returns fully typed models.
        """
        normalized: List[PostSchema] = []
        for item in raw_records:
            video_id = item.get("id")
            snippet = item.get("snippet", {})
            stats = item.get("statistics", {})
            # Parse timestamp robustly
            posted_at = (
                isoparse(snippet.get("publishedAt"))
                if snippet.get("publishedAt")
                else datetime.utcnow()
            )
            # Determine content type (simple inference based on duration if available)
            content_type = "Video"
            # Build PostSchema
            post = PostSchema(
                id=f"youtube_{video_id}",
                platform="youtube",
                platform_post_id=video_id,
                content=snippet.get("title", ""),
                posted_at=posted_at,
                url=f"https://www.youtube.com/watch?v={video_id}",
                category=self._infer_category(snippet.get("tags", [])),
                metrics={
                    "views": int(stats.get("viewCount", 0)),
                    "likes": int(stats.get("likeCount", 0)),
                    "comments": int(stats.get("commentCount", 0)),
                    "shares": 0,
                    "saves": 0,
                    "new_followers": 0,
                },
                content_type=content_type,
                hashtags="",
            )
            normalized.append(post)
        return normalized

    @staticmethod
    def _infer_category(tags: List[str]) -> str:
        """Heuristic to map YouTube tags to a predefined category.

        Performs substring matching to capture broader tag variations.
        """
        category_keywords = {
            "career": "Career",
            "education": "Education",
            "tech": "Technology",
            "technology": "Technology",
            "finance": "Finance",
            "mental": "Mental Health",
            "productivity": "Productivity",
            "fitness": "Fitness",
            "relationship": "Relationships",
            "relationships": "Relationships",
        }
        lowered_tags = [t.lower() for t in tags]
        for keyword, category in category_keywords.items():
            if any(keyword in tag for tag in lowered_tags):
                return category
        return "Other"


# Simple API client with retry & quota handling
class YouTubeAPIClient:
    """Thin wrapper around the YouTube Data API with retry and quota awareness."""

    def __init__(self, api_key: str, logger, timeout: int = 10, max_retries: int = 3):
        self.api_key = api_key
        self.logger = logger
        self.timeout = timeout
        self.max_retries = max_retries
        self.endpoint = YouTubeCollector.API_ENDPOINT
        self.session = requests.Session()

    def fetch_videos(self, ids: str) -> List[Dict[str, Any]]:
        params = {
            "part": "snippet,statistics",
            "id": ids,
            "key": self.api_key,
        }
        attempt = 0
        while attempt < self.max_retries:
            try:
                resp = self.session.get(
                    self.endpoint, params=params, timeout=self.timeout
                )
                if resp.status_code in (403, 429):
                    self.logger.warning(
                        f"YouTube API quota limit reached (status {resp.status_code})."
                    )
                    # Log detailed error if present
                    try:
                        err = resp.json().get("error", {})
                        self.logger.error(err)
                    except Exception:
                        pass
                    break
                resp.raise_for_status()
                data = resp.json()
                return data.get("items", [])
            except requests.RequestException as exc:
                attempt += 1
                backoff = (2**attempt) + random.uniform(0, 1)
                self.logger.error(
                    f"YouTube API request failed (attempt {attempt}/{self.max_retries}): {exc}. Retrying in {backoff:.2f}s."
                )
                time.sleep(backoff)
        return []
