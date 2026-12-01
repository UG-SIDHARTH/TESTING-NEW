"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parents[3]
_DEFAULT_SQLITE_PATH = Path(__file__).resolve().parents[2] / "apollon_dev.db"


class Settings(BaseSettings):
    """Application settings; secrets are loaded from environment or .env only."""

    model_config = SettingsConfigDict(
        env_file=(_REPO_ROOT / ".env", Path(__file__).resolve().parents[2] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="development")
    app_name: str = Field(default="APOLLON Brain")
    brain_host: str = Field(default="127.0.0.1")
    brain_port: int = Field(default=8000)
    cors_origins: str = Field(
        default=(
            "http://localhost:8081,http://127.0.0.1:8081,"
            "http://localhost:19006,http://127.0.0.1:19006"
        )
    )
    database_url: str = Field(default=f"sqlite+aiosqlite:///{_DEFAULT_SQLITE_PATH.as_posix()}")

    # Backend-only security & provider settings (never serialized to public endpoints)
    jwt_secret_key: str = Field(default="dev-only-change-before-production-minimum-32-bytes")
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=60)

    allow_mock_providers: bool = Field(default=True)
    rate_limit_enabled: bool = Field(default=True)
    rate_limit_auth_per_min: int = Field(default=60)
    rate_limit_upload_per_min: int = Field(default=60)
    rate_limit_api_per_min: int = Field(default=300)
    ollama_base_url: str = Field(default="http://127.0.0.1:11434")
    ollama_model: str = Field(default="llama3.2:3b")
    gpt_oss_base_url: str = Field(default="")
    gpt_oss_api_key: str = Field(default="")
    gpt_oss_model: str = Field(default="openai/gpt-oss-20b")
    perplexity_api_key: str = Field(default="")
    perplexity_model: str = Field(default="sonar-pro")
    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-2.5-flash")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
