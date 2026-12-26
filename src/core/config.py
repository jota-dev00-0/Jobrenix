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
    job_service_base_url: str = "http://127.0.0.1:8001"
    job_service_api_key: str | None = None
    job_service_timeout_seconds: float = 10.0
    llm_provider: str = "groq"
    groq_api_key: str | None = None
    groq_model: str = "openai/gpt-oss-20b"
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_timeout_seconds: float = 30.0
    embedding_provider: str = "fastembed"
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    tavily_api_key: str | None = None
    jooble_api_key: str | None = None
    jooble_domain: str = "br.jooble.org"
    serpapi_api_key: str | None = None
    serpapi_engine: str = "google_jobs"
    serpapi_gl: str = "br"
    serpapi_hl: str = "pt"
    radar_base_url: str = "https://radardeempregos.com"
    radar_fetch_details: bool = True
    radar_request_delay_seconds: float = 0.5
    local_workspace_id: str = "default"
    matching_config_path: Path = Field(default=Path("config/matching.yaml"))

    @property
    def upload_max_bytes(self) -> int:
        return self.upload_max_mb * 1024 * 1024


def load_settings() -> Settings:
    return Settings()
