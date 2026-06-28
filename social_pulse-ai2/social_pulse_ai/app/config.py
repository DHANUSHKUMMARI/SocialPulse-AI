import os
import yaml
from pydantic import BaseSettings, Field
from typing import Any, Dict


class Settings(BaseSettings):
    # Database settings
    db_host: str = Field(..., env="DB_HOST")
    db_port: int = Field(..., env="DB_PORT")
    db_name: str = Field(..., env="DB_NAME")
    db_user: str = Field(..., env="DB_USER")
    db_password: str = Field(..., env="DB_PASSWORD")

    # Optional API keys
    youtube_api_key: str | None = Field(default=None, env="YOUTUBE_API_KEY")
    instagram_access_token: str | None = Field(
        default=None, env="INSTAGRAM_ACCESS_TOKEN"
    )
    jwt_secret: str | None = Field(default=None, env="JWT_SECRET")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @classmethod
    def load_yaml(cls, env: str = "development") -> Dict[str, Any]:
        """Load environment‑specific YAML file and overlay on Settings.
        The YAML files reside in the ``configs/`` directory.
        """
        yaml_path = os.path.join(
            os.path.dirname(__file__), "..", "configs", f"{env}.yaml"
        )
        if os.path.exists(yaml_path):
            with open(yaml_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            return data
        return {}

    @classmethod
    def create(cls, env: str = "development") -> "Settings":
        """Combine YAML defaults with environment variables.
        ``env`` corresponds to the YAML file name (development/production/testing).
        """
        yaml_conf = cls.load_yaml(env)
        return cls(**yaml_conf)
