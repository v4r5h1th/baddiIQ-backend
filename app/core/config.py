from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="BADDYIQ_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "BaddyIQ API"
    environment: Literal["development", "test", "staging", "production"] = "development"
    log_level: str = Field(default="INFO", pattern=r"^(CRITICAL|ERROR|WARNING|INFO|DEBUG)$")
    database_url: str = "sqlite:///./baddyiq.db"
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_jwt_secret: str = ""
    supabase_jwt_issuer: str = ""
    cors_origins: list[str] = ["http://localhost:8081"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
