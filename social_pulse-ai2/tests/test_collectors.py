"""
SocialPulse AI - Data Collectors Unit Tests

Validates YouTube, Instagram, TikTok collectors (mock and API interfaces)
and the CSV Uploader file processing and schema translation.
"""

import pytest
import pandas as pd
from pathlib import Path
from unittest.mock import MagicMock, patch

from backend.collectors.base_collector import BaseCollector
from backend.collectors.youtube_collector import YouTubeCollector
from backend.collectors.instagram_collector import InstagramCollector
from backend.collectors.tiktok_collector import TikTokCollector
from backend.collectors.csv_uploader import CSVUploader


class TestCollectors:
    """Tests the functionality of platform collectors in mock mode."""

    @pytest.mark.parametrize("collector_class,platform_name", [
        (YouTubeCollector, "youtube"),
        (InstagramCollector, "instagram"),
        (TikTokCollector, "tiktok")
    ])
    def test_mock_collector_output(self, collector_class, platform_name):
        """Verifies mock collectors return correct schemas and counts."""
        collector = collector_class(mock_mode=True)
        assert collector.platform == platform_name
        assert collector.mock_mode is True
        
        raw_data = collector.collect(limit=15)
        assert isinstance(raw_data, list)
        assert len(raw_data) == 15
        
        # Validate schema structure
        df = collector.normalize(raw_data)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 15
        assert collector.validate(df) is True
        
        # Check primary keys and platform alignment
        assert "post_id" in df.columns
        assert "platform" in df.columns
        assert (df["platform"] == platform_name).all()
        assert (df["views"] >= 0).all()
        assert (df["likes"] >= 0).all()
        assert (df["comments"] >= 0).all()


class TestCSVUploader:
    """Tests CSV upload, layout detection, and column mapping features."""

    def test_detect_universal_format(self, tmp_path):
        """Verifies layout detection for SocialPulse Universal CSV."""
        uploader = CSVUploader(upload_dir=tmp_path)
        
        data = {
            "post_id": ["U1", "U2"],
            "platform": ["youtube", "instagram"],
            "views": [100, 200],
            "likes": [10, 20],
            "posted_at": ["2026-01-01T12:00:00Z", "2026-01-02T12:00:00Z"]
        }
        df = pd.DataFrame(data)
        csv_file = tmp_path / "universal.csv"
        df.to_csv(csv_file, index=False)
        
        detected = uploader._detect_platform(df)
        assert detected == "universal"
        
        # Process and check output
        norm_df = uploader.process_upload(csv_file)
        assert len(norm_df) == 2
        assert norm_df.loc[0, "post_id"] == "U1"
        assert norm_df.loc[1, "platform"] == "instagram"

    def test_detect_and_normalize_youtube_csv(self, tmp_path):
        """Verifies layout detection and mapping for YouTube Analytics export."""
        uploader = CSVUploader(upload_dir=tmp_path)
        
        data = {
            "Video ID": ["vid123"],
            "Video title": ["My Amazing Short"],
            "Video publish time": ["Jan 1, 2026"],
            "Views": [5000],
            "Likes": [250],
            "Comments": [15],
            "Watch time (hours)": [1.5],
            "Subscribers": [5]
        }
        df = pd.DataFrame(data)
        csv_file = tmp_path / "yt_export.csv"
        df.to_csv(csv_file, index=False)
        
        detected = uploader._detect_platform(df)
        assert detected == "youtube"
        
        norm_df = uploader.process_upload(csv_file)
        assert len(norm_df) == 1
        assert norm_df.loc[0, "post_id"] == "YT_vid123"
        assert norm_df.loc[0, "platform"] == "youtube"
        assert norm_df.loc[0, "views"] == 5000
        assert norm_df.loc[0, "watch_time_minutes"] == 90.0  # 1.5 * 60
        assert norm_df.loc[0, "followers_gained"] == 5

    def test_detect_and_normalize_instagram_csv(self, tmp_path):
        """Verifies layout detection and mapping for Instagram Insights export."""
        uploader = CSVUploader(upload_dir=tmp_path)
        
        data = {
            "Post ID": ["ig789"],
            "Published Date": ["2026-05-15 10:00:00"],
            "Impressions": [12000],
            "Likes": [850],
            "Comments": [35],
            "Saves": [90],
            "Shares": [45]
        }
        df = pd.DataFrame(data)
        csv_file = tmp_path / "ig_export.csv"
        df.to_csv(csv_file, index=False)
        
        detected = uploader._detect_platform(df)
        assert detected == "instagram"
        
        norm_df = uploader.process_upload(csv_file)
        assert len(norm_df) == 1
        assert norm_df.loc[0, "post_id"] == "IG_ig789"
        assert norm_df.loc[0, "platform"] == "instagram"
        assert norm_df.loc[0, "views"] == 12000  # Impressions mapped to views
        assert norm_df.loc[0, "saves"] == 90
        assert norm_df.loc[0, "shares"] == 45

    def test_empty_csv_raises_or_returns_empty(self, tmp_path):
        """Verifies behavior on parsing an empty CSV file."""
        uploader = CSVUploader(upload_dir=tmp_path)
        
        csv_file = tmp_path / "empty.csv"
        # Create empty file
        open(csv_file, "w").close()
        
        # Should raise ValueError since it's empty/unreadable
        with pytest.raises(ValueError):
            uploader.process_upload(csv_file)

    def test_invalid_platform_format_raises_error(self, tmp_path):
        """Verifies error handling for completely unrecognized column formats."""
        uploader = CSVUploader(upload_dir=tmp_path)
        
        data = {
            "Unknown Col A": [1, 2],
            "Strange Metric": [10, 20]
        }
        df = pd.DataFrame(data)
        csv_file = tmp_path / "unknown.csv"
        df.to_csv(csv_file, index=False)
        
        with pytest.raises(ValueError) as exc_info:
            uploader.process_upload(csv_file)
        assert "Unsupported CSV format" in str(exc_info.value)
