from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = Path(__file__).resolve().parents[1]

AWS_REGIONS: list[dict[str, str]] = [
    {"code": "us-east-1", "name": "US East (N. Virginia)"},
    {"code": "us-east-2", "name": "US East (Ohio)"},
    {"code": "us-west-2", "name": "US West (Oregon)"},
    {"code": "eu-west-1", "name": "Europe (Ireland)"},
    {"code": "eu-central-1", "name": "Europe (Frankfurt)"},
    {"code": "ap-south-1", "name": "Asia Pacific (Mumbai)"},
    {"code": "ap-southeast-1", "name": "Asia Pacific (Singapore)"},
    {"code": "ap-southeast-2", "name": "Asia Pacific (Sydney)"},
]

VALID_AWS_REGION_CODES: set[str] = {region["code"] for region in AWS_REGIONS}


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    app_name: str = "AWS AI Research Assistant Enterprise"
    app_version: str = "2.0.0"
    ai_mode: Literal["mock", "bedrock"] = "mock"
    aws_region: str = "us-east-1"
    bedrock_model_id: str = "anthropic.claude-3-5-sonnet-20241022-v2:0"
    aws_s3_bucket: str = ""
    aws_rds_host: str = ""
    tavily_api_key: str = ""
    enable_web_sources: bool = True
    enable_wikimedia_images: bool = True
    sqlite_db_path: str = "data/research_assistant.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Return non-empty CORS origins parsed from comma-separated config."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_sqlite_path(self) -> Path:
        """Resolve SQLite database path relative to the backend root if not absolute."""
        db_path = Path(self.sqlite_db_path)
        if db_path.is_absolute():
            return db_path
        return BACKEND_ROOT / db_path


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
