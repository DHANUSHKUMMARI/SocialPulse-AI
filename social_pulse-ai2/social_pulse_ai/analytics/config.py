import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    APP_NAME: str = "SocialPulse AI"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    SOCIAL_PULSE_API_KEY: str = "test-key"
    DATABASE_URL: str = ""
    ENABLE_MONITORING: bool = True
    ENABLE_RECOMMENDATIONS: bool = False
    ENABLE_EXPLAINABILITY: bool = False

    # Model configuration
    MODEL_DIRECTORY: str = "./models"
    MODEL_NAME: str = "social_classifier"
    MODEL_VERSION: str = "1.0.0"
    # Feature columns expected in prediction requests.
    FEATURE_COLUMNS: list[str] = []
    API_MODEL_VERSION: str = "1.0.0"

    # Feature store
    FEATURE_STORE_DIRECTORY: str = "./feature_store"
    MAX_BATCH_SIZE: int = 100

    # Future‑proof flags
    ENABLE_MODEL_CACHE: bool = True
    ENABLE_MODEL_WARMUP: bool = True
    MODEL_TIMEOUT_SECONDS: int = 5
    DEFAULT_CONFIDENCE_THRESHOLD: float = 0.5

    # API prefixes and docs
    API_PREFIX: str = "/api/v1"
    ENABLE_DOCS: bool = True
    ENABLE_REDOC: bool = True

    @property
    def database_url(self) -> str:
        return self.DATABASE_URL or os.getenv("POSTGRES_URL", "")

    model_config = SettingsConfigDict(env_prefix="", case_sensitive=False)


def get_settings() -> Settings:
    return Settings()
