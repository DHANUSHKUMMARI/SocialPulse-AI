"""
SocialPulse AI - Pytest Configuration and Fixtures

Defines reusable mock datasets, database session fixtures, and config overrides
for the unit and integration test suites.

Business Purpose:
    Enables highly isolation-tested, deterministic unit testing of data
    processing and pipeline logic without requiring external connections to
    live social APIs or physical databases.
"""

import pytest
import pandas as pd
import numpy as np
from unittest.mock import MagicMock
from datetime import datetime, timedelta

from backend.config import Settings, AppSettings, DatabaseSettings


# Docker availability helper
def _docker_available() -> bool:
    """Return True if a Docker daemon is reachable, else False."""
    try:
        from testcontainers.core.docker_client import DockerClient

        DockerClient().version()
        return True
    except Exception:
        return False


def pytest_collection_modifyitems(config, items):
    """Skip integration/postgres tests if Docker is not available."""
    if not _docker_available():
        skip_marker = pytest.mark.skip(
            reason="Docker daemon not available – skipping integration tests"
        )
        for item in items:
            if "integration" in item.keywords or "postgres" in item.keywords:
                item.add_marker(skip_marker)


@pytest.fixture
def settings_override():
    """Returns a mock configuration settings object for tests."""
    app_set = AppSettings(env="testing", log_level="DEBUG")
    db_set = DatabaseSettings(
        host="localhost",
        port=5432,
        name="socialpulse_test_db",
        user="postgres",
        password="password",
    )
    return Settings(db=db_set, app=app_set)


@pytest.fixture
def mock_db_session():
    """Returns a mocked SQLAlchemy session."""
    session = MagicMock()
    # Mock connection, transaction context managers
    session.commit = MagicMock()
    session.rollback = MagicMock()
    session.add = MagicMock()
    session.bulk_insert_mappings = MagicMock()
    return session


@pytest.fixture
def sample_posts_df():
    """Returns a valid, schema-compliant pandas DataFrame (20 rows)."""
    np.random.seed(42)
    rows = []
    topics = ["Mental Health", "Career", "Finance", "Productivity"]
    platforms = ["youtube", "instagram", "tiktok"]
    content_types = ["video", "reel", "short"]

    start_date = datetime.utcnow() - timedelta(days=30)

    for i in range(20):
        platform = platforms[i % len(platforms)]
        topic = topics[i % len(topics)]
        content_type = content_types[i % len(content_types)]
        posted_at = start_date + timedelta(days=i, hours=i)

        views = 1000 + i * 500
        likes = int(views * 0.05)
        comments = int(views * 0.01)
        shares = int(views * 0.02)
        saves = int(views * 0.03) if platform == "instagram" else 0

        rows.append(
            {
                "post_id": f"{platform[:2].upper()}_post_{i}",
                "platform": platform,
                "topic": topic,
                "content_type": content_type,
                "posted_at": pd.to_datetime(posted_at, utc=True),
                "title": f"Test post title {i} about {topic}",
                "url": f"https://{platform}.com/posts/{i}",
                "hashtags": f"#{topic.lower().replace(' ', '')},#test",
                "caption_length": 40 + i,
                "posting_hour": posted_at.hour,
                "posting_day_of_week": posted_at.strftime("%A"),
                "views": views,
                "likes": likes,
                "comments": comments,
                "shares": shares,
                "saves": saves,
                "watch_time_minutes": float(1.5 * i),
                "retention_rate": 0.50 + (i * 0.01),
                "followers_gained": i * 5,
                "engagement_rate": 0.0,  # Uncalculated defaults
                "viral_score": 0.0,
                "snapshot_date": datetime.utcnow().date(),
            }
        )

    return pd.DataFrame(rows)


@pytest.fixture
def sample_invalid_df(sample_posts_df):
    """Returns a DataFrame containing intentional, warning/error data anomalies."""
    df_err = sample_posts_df.copy()

    # Introduce critical validation errors
    df_err.loc[0, "post_id"] = np.nan  # Null PK (Critical Error)
    df_err.loc[1, "platform"] = "snapchat"  # Unsupported platform (Critical Error)
    df_err.loc[2, "posted_at"] = pd.NaT  # Null publishing date (Critical Error)

    # Introduce repairable validation warnings
    df_err.loc[3, "views"] = -100  # Negative view count (Warning)
    df_err.loc[4, "likes"] = -10  # Negative likes count (Warning)
    df_err.loc[5, "retention_rate"] = 1.5  # Out-of-bounds retention (Warning)
    df_err.loc[6, "posted_at"] = pd.Timestamp.utcnow() + pd.Timedelta(
        days=5
    )  # Future publishing date (Warning)

    return df_err


@pytest.fixture
def sample_youtube_raw():
    """Returns a raw YouTube collector list of dicts."""
    return [
        {
            "post_id": f"YT_raw_{i}",
            "platform": "youtube",
            "topic": "Career",
            "content_type": "video",
            "posted_at": (datetime.utcnow() - timedelta(days=i)).isoformat() + "Z",
            "title": f"Raw Youtube Video Title {i}",
            "url": f"https://youtube.com/watch?v=raw_{i}",
            "views": 10000 * (i + 1),
            "likes": 500 * (i + 1),
            "comments": 100 * (i + 1),
            "shares": 50,
            "saves": 0,
            "watch_time_minutes": 2.5 * i,
            "retention_rate": 0.45,
            "followers_gained": 20,
            "caption_length": 150,
            "hashtags": "#career,#youtube",
        }
        for i in range(5)
    ]


@pytest.fixture
def sample_instagram_raw():
    """Returns a raw Instagram collector list of dicts."""
    return [
        {
            "post_id": f"IG_raw_{i}",
            "platform": "instagram",
            "topic": "Mental Health",
            "content_type": "reel",
            "posted_at": (datetime.utcnow() - timedelta(days=i)).isoformat() + "Z",
            "title": f"Raw Instagram Reel {i}",
            "url": f"https://instagram.com/p/raw_{i}",
            "views": 8000 * (i + 1),
            "likes": 600 * (i + 1),
            "comments": 120 * (i + 1),
            "shares": 80,
            "saves": 110 * (i + 1),
            "watch_time_minutes": 0.3 * i,
            "retention_rate": 0.60,
            "followers_gained": 15,
            "caption_length": 80,
            "hashtags": "#mentalhealth,#reel",
        }
        for i in range(5)
    ]


@pytest.fixture
def sample_tiktok_raw():
    """Returns a raw TikTok collector list of dicts."""
    return [
        {
            "post_id": f"TT_raw_{i}",
            "platform": "tiktok",
            "topic": "Relationships",
            "content_type": "video",
            "posted_at": (datetime.utcnow() - timedelta(days=i)).isoformat() + "Z",
            "title": f"Raw TikTok video {i}",
            "url": f"https://tiktok.com/@creator/video/raw_{i}",
            "views": 25000 * (i + 1),
            "likes": 2000 * (i + 1),
            "comments": 350 * (i + 1),
            "shares": 400 * (i + 1),
            "saves": 300,
            "watch_time_minutes": 0.25 * i,
            "retention_rate": 0.75,
            "followers_gained": 120,
            "caption_length": 50,
            "hashtags": "#relationships,#fyp",
        }
        for i in range(5)
    ]


# --- PostgreSQL Testcontainers fixtures ---
import os
import pytest
from testcontainers.postgres import PostgresContainer


@pytest.fixture(scope="session")
def postgres_container():
    """Start a PostgreSQL container for the test session using postgres:15-alpine.
    If Docker is not available, skip the integration tests.
    """
    if not _docker_available():
        pytest.skip(
            "Docker daemon not available – skipping PostgreSQL integration tests.",
            allow_module_level=True,
        )
    with PostgresContainer(image="postgres:15-alpine") as container:
        # Set POSTGRES_URL for the project's connection helper
        postgres_url = container.get_connection_url()
        os.environ["POSTGRES_URL"] = postgres_url
        # Clear engine cache to ensure a fresh connection
        from social_pulse_ai.warehouse import connection as conn_mod

        conn_mod._engine_cache.clear()
        yield postgres_url
        # Cleanup
        os.environ.pop("POSTGRES_URL", None)
        conn_mod._engine_cache.clear()


@pytest.fixture(scope="function")
def engine(postgres_container):
    """Provide a SQLAlchemy Engine connected to the PostgreSQL container via the project helper."""
    from social_pulse_ai.warehouse import connection as conn_mod

    conn_mod._engine_cache.clear()
    return conn_mod.get_engine()


def get_inspector(engine):
    """Helper to obtain a SQLAlchemy Inspector for a given engine."""
    from sqlalchemy import inspect

    return inspect(engine)
