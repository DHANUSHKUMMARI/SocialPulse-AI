"""
SocialPulse AI - Application Configuration

Loads all settings from environment variables via python-dotenv.
Provides a single Settings object used across the entire application.

Business Purpose:
    Centralizes all configuration to make the app easily deployable
    to different environments (dev, staging, production) without
    touching source code.
"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from dotenv import load_dotenv
import logging

# Load .env file from project root
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

logger = logging.getLogger(__name__)


@dataclass
class DatabaseSettings:
    """PostgreSQL connection settings."""

    host: str = field(default_factory=lambda: os.getenv("DB_HOST", "localhost"))
    port: int = field(default_factory=lambda: int(os.getenv("DB_PORT", "5432")))
    name: str = field(default_factory=lambda: os.getenv("DB_NAME", "socialpulse_db"))
    user: str = field(default_factory=lambda: os.getenv("DB_USER", "postgres"))
    password: str = field(default_factory=lambda: os.getenv("DB_PASSWORD", "postgres"))
    pool_size: int = field(default_factory=lambda: int(os.getenv("DB_POOL_SIZE", "10")))
    max_overflow: int = field(
        default_factory=lambda: int(os.getenv("DB_MAX_OVERFLOW", "20"))
    )

    @property
    def url(self) -> str:
        """Build the PostgreSQL connection URL.
        If a full DATABASE_URL environment variable is provided, use it directly.
        Otherwise construct a URL from individual components.
        """
        db_url = os.getenv("DATABASE_URL")
        if db_url:
            return db_url
        # Build PostgreSQL URL
        return (
            f"postgresql+psycopg2://{self.user}:{self.password}"
            f"@{self.host}:{self.port}/{self.name}"
        )


@dataclass
class YouTubeSettings:
    """YouTube Data API v3 settings."""

    api_key: str = field(default_factory=lambda: os.getenv("YOUTUBE_API_KEY", ""))
    channel_id: str = field(default_factory=lambda: os.getenv("YOUTUBE_CHANNEL_ID", ""))
    mock_mode: bool = field(
        default_factory=lambda: not bool(os.getenv("YOUTUBE_API_KEY", ""))
    )


@dataclass
class InstagramSettings:
    """Instagram Graph API settings."""

    access_token: str = field(
        default_factory=lambda: os.getenv("INSTAGRAM_ACCESS_TOKEN", "")
    )
    account_id: str = field(
        default_factory=lambda: os.getenv("INSTAGRAM_ACCOUNT_ID", "")
    )
    mock_mode: bool = field(
        default_factory=lambda: not bool(os.getenv("INSTAGRAM_ACCESS_TOKEN", ""))
    )


@dataclass
class TikTokSettings:
    """TikTok API settings."""

    access_token: str = field(
        default_factory=lambda: os.getenv("TIKTOK_ACCESS_TOKEN", "")
    )
    mock_mode: bool = field(
        default_factory=lambda: not bool(os.getenv("TIKTOK_ACCESS_TOKEN", ""))
    )


@dataclass
class OpenAISettings:
    """OpenAI API settings (for Phase 10 AI Assistant)."""

    api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))


@dataclass
class AppSettings:
    """General application settings."""

    env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    root_dir: Path = ROOT_DIR
    data_dir: Path = field(
        default_factory=lambda: ROOT_DIR / os.getenv("DATA_DIR", "data")
    )
    raw_data_dir: Path = field(
        default_factory=lambda: ROOT_DIR / os.getenv("RAW_DATA_DIR", "data/raw")
    )
    processed_data_dir: Path = field(
        default_factory=lambda: ROOT_DIR
        / os.getenv("PROCESSED_DATA_DIR", "data/processed")
    )
    upload_dir: Path = field(
        default_factory=lambda: ROOT_DIR / os.getenv("UPLOAD_DIR", "data/uploads")
    )
    synthetic_post_count: int = field(
        default_factory=lambda: int(os.getenv("SYNTHETIC_POST_COUNT", "18000"))
    )
    synthetic_comment_count: int = field(
        default_factory=lambda: int(os.getenv("SYNTHETIC_COMMENT_COUNT", "55000"))
    )

    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.env == "production"

    def ensure_directories(self) -> None:
        """Create all required data directories if they don't exist."""
        dirs = [
            self.data_dir,
            self.raw_data_dir,
            self.processed_data_dir,
            self.upload_dir,
            self.data_dir / "synthetic",
        ]
        for d in dirs:
            d.mkdir(parents=True, exist_ok=True)
        logger.debug("Data directories verified/created.")


@dataclass
class Settings:
    """Master settings container for SocialPulse AI."""

    db: DatabaseSettings = field(default_factory=DatabaseSettings)
    youtube: YouTubeSettings = field(default_factory=YouTubeSettings)
    instagram: InstagramSettings = field(default_factory=InstagramSettings)
    tiktok: TikTokSettings = field(default_factory=TikTokSettings)
    openai: OpenAISettings = field(default_factory=OpenAISettings)
    app: AppSettings = field(default_factory=AppSettings)

    def configure_logging(self) -> None:
        """Configure application-wide structured logging."""
        level = getattr(logging, self.app.log_level.upper(), logging.INFO)
        logging.basicConfig(
            level=level,
            format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
            force=True,
        )
        logger.info(
            f"SocialPulse AI starting | env={self.app.env} | log_level={self.app.log_level}"
        )


# Singleton settings instance — import this throughout the app
settings = Settings()
settings.app.ensure_directories()
settings.configure_logging()
