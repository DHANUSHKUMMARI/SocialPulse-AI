"""
SocialPulse AI - ETL Pipeline Integration Tests

Tests the end-to-end Extract -> Transform -> Load orchestration, database persistence,
Parquet/CSV local file exports, and CSV ingestion workflows using an in-memory SQLite DB.
"""

import os
import pytest
import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.config import settings
from backend.database.connection import Base
from backend.database.models import Post, EngagementMetric, IngestionLog
from backend.pipeline.etl_pipeline import ETLPipeline


class TestETLPipelineIntegration:
    """Integration tests for the ETL pipeline using an in-memory SQLite database."""

    @pytest.fixture(autouse=True)
    def setup_db(self, tmp_path):
        """Sets up in-memory SQLite schema for each integration test."""
        # Force SQLite in-memory for testing
        self.engine = create_engine("sqlite:///:memory:")
        self.Session = sessionmaker(bind=self.engine)
        
        # Create all tables
        Base.metadata.create_all(self.engine)
        
        # Override config paths to use temporary directory
        settings.app.processed_data_dir = tmp_path / "processed"
        settings.app.raw_data_dir = tmp_path / "raw"
        settings.app.upload_dir = tmp_path / "uploads"
        settings.app.ensure_directories()
        
        yield
        
        # Teardown database
        Base.metadata.drop_all(self.engine)

    def test_full_pipeline_run_success(self):
        """Verifies end-to-end pipeline run from mock collection to SQLite load and Parquet export."""
        session = self.Session()
        pipeline = ETLPipeline(db_session=session)
        
        # Run pipeline in mock mode for 2 platforms with a small limit
        summary = pipeline.run(
            platforms=["youtube", "instagram"],
            mock_mode=True,
            limit=10
        )
        
        # Check high-level stats
        assert summary["status"] == "success"
        assert summary["total_extracted"] == 20
        assert summary["total_loaded"] == 20
        assert summary["total_failed"] == 0
        
        # Verify database tables were populated
        posts = session.query(Post).all()
        assert len(posts) == 20
        
        metrics = session.query(EngagementMetric).all()
        assert len(metrics) == 20
        
        logs = session.query(IngestionLog).all()
        assert len(logs) == 2  # One log entry per platform
        assert logs[0].status == "success"
        
        # Verify local file exports
        processed_dir = settings.app.processed_data_dir
        assert (processed_dir / "content_performance.parquet").exists()
        assert (processed_dir / "content_performance.csv").exists()
        
        # Read exported files to verify contents
        df_parquet = pd.read_parquet(processed_dir / "content_performance.parquet")
        assert len(df_parquet) == 20
        assert "viral_score" in df_parquet.columns
        assert "engagement_rate" in df_parquet.columns
        
        session.close()

    def test_pipeline_upsert_logic(self):
        """Verifies database upsert (ON CONFLICT DO UPDATE) behavior when importing identical keys."""
        session = self.Session()
        pipeline = ETLPipeline(db_session=session)
        
        # 1. Run pipeline first time
        pipeline.run(platforms=["youtube"], mock_mode=True, limit=5)
        
        posts_1 = session.query(Post).all()
        assert len(posts_1) == 5
        
        # Get one post_id to tracking updates
        target_post_id = posts_1[0].post_id
        orig_title = posts_1[0].title
        
        # 2. Extract the post and modify its details in a manual mock list
        manual_raw = [{
            "post_id": target_post_id,
            "platform": "youtube",
            "topic": "Education",
            "content_type": "video",
            "posted_at": "2026-06-01T12:00:00Z",
            "title": "UPDATED TITLE FOR UPSERT TEST",
            "url": "https://youtube.com/watch?test",
            "views": 999999,  # Boosted views
            "likes": 50000,
            "comments": 2000,
            "shares": 100,
            "saves": 0,
            "watch_time_minutes": 1500.0,
            "retention_rate": 0.85,
            "followers_gained": 500
        }]
        
        # 3. Run transformation and load manually via pipeline hooks
        clean_df, _ = pipeline._transform(manual_raw, "youtube")
        pipeline._load(clean_df)
        
        # Verify database record count remains 5 (no duplicates)
        posts_2 = session.query(Post).all()
        assert len(posts_2) == 5
        
        # Verify the post details were updated
        updated_post = session.query(Post).filter_by(post_id=target_post_id).first()
        assert updated_post.title == "UPDATED TITLE FOR UPSERT TEST"
        
        updated_metric = session.query(EngagementMetric).filter_by(post_id=target_post_id).first()
        assert updated_metric.views == 999999
        assert updated_metric.viral_score > 0.0  # Derived score recalculation on load
        
        session.close()

    def test_pipeline_csv_ingestion_success(self, tmp_path):
        """Verifies ingestion flow of uploaded CSV files into the database."""
        session = self.Session()
        pipeline = ETLPipeline(db_session=session)
        
        # Create a mock Universal CSV file
        data = {
            "post_id": ["U_01", "U_02", "U_03"],
            "platform": ["youtube", "instagram", "tiktok"],
            "topic": ["Career", "Fitness", "Relationships"],
            "content_type": ["video", "image", "video"],
            "posted_at": ["2026-01-01T12:00:00Z", "2026-01-02T12:00:00Z", "2026-01-03T12:00:00Z"],
            "title": ["Title 1", "Title 2", "Title 3"],
            "views": [1000, 2000, 3000],
            "likes": [50, 100, 150],
            "comments": [10, 20, 30],
            "shares": [5, 10, 15],
            "saves": [0, 50, 0]
        }
        df = pd.DataFrame(data)
        csv_file = tmp_path / "uploads" / "upload_test.csv"
        df.to_csv(csv_file, index=False)
        
        # Run CSV ingestion
        summary = pipeline.run_csv_ingestion(csv_file, platform="universal")
        
        assert summary["status"] == "success"
        assert summary["extracted"] == 3
        assert summary["loaded"] == 3
        assert summary["failed"] == 0
        
        # Verify DB loaded
        posts = session.query(Post).all()
        assert len(posts) == 3
        
        session.close()
