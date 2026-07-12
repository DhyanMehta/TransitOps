"""
Application configuration via pydantic-settings.
Reads all values from .env — no hardcoded secrets.
"""
from __future__ import annotations

from functools import lru_cache
from typing import List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Single source of truth for all env-driven config."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # --- Database (Neon Postgres) ---
    DATABASE_URL: str  # e.g. postgresql+asyncpg://...?ssl=require

    # --- JWT ---
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # --- App ---
    APP_NAME: str = "TransitOps"
    DEBUG: bool = False
    CORS_ORIGINS: Optional[List[str]] = None

    # --- Account lockout ---
    MAX_FAILED_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_DURATION_MINUTES: int = 15


@lru_cache()
def get_settings() -> Settings:
    return Settings()
