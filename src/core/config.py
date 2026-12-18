from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "local"
    workspace_root: Path = Field(default=Path(".workspace"))
    upload_max_mb: int = 10
    database_url: str = "postgresql+psycopg://career:career@localhost:5432/career_agent"
    llm_provider: str = "mock"
    embedding_provider: str = "mock"
    tavily_api_key: str | None = None
    brightdata_api_key: str | None = None
    radar_api_key: str | None = None
    matching_config_path: Path = Field(default=Path("config/matching.yaml"))

    @property
    def upload_max_bytes(self) -> int:
        return self.upload_max_mb * 1024 * 1024


def load_settings() -> Settings:
    return Settings()
