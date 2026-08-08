"""Application configuration loaded from environment variables.

Used to wire the FastAPI app, Postgres, and Redis containers defined in
docker-compose.yml for local development and production deployments.
"""
from functools import lru_cache
from typing import List, Optional

from pydantic import AnyUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central runtime configuration for the Snapp URL Shortener API."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False
    )

    app_name: str = Field(default="snapp-url-shortener")
    environment: str = Field(default="development")
    debug: bool = Field(default=False)

    secret_key: str = Field(default="insecure-dev-secret-change-me", min_length=8)
    api_key_header_name: str = Field(default="X-API-Key")

    database_url: str = Field(
        default="postgresql+asyncpg://snapp:snapp@postgres:5432/snapp"
    )
    redis_url: str = Field(default="redis://redis:6379/0")

    redis_cache_ttl_seconds: int = Field(default=3600, ge=1)
    rate_limit_per_minute: int = Field(default=60, ge=1)
    default_slug_length: int = Field(default=7, ge=4, le=32)

    cors_origins: List[str] = Field(default_factory=lambda: ["http://localhost:3000"])

    postgres_user: Optional[str] = Field(default="snapp")
    postgres_password: Optional[str] = Field(default="snapp")
    postgres_db: Optional[str] = Field(default="snapp")

    @field_validator("database_url")
    @classmethod
    def _validate_database_url(cls, value: str) -> str:
        allowed_prefixes = ("postgresql://", "postgresql+asyncpg://")
        if not value.startswith(allowed_prefixes):
            raise ValueError(
                "database_url must start with 'postgresql://' or "
                "'postgresql+asyncpg://'"
            )
        return value

    @field_validator("redis_url")
    @classmethod
    def _validate_redis_url(cls, value: str) -> str:
        if not value.startswith("redis://") and not value.startswith("rediss://"):
            raise ValueError("redis_url must start with 'redis://' or 'rediss://'")
        return value

    @field_validator("secret_key")
    @classmethod
    def _warn_on_default_secret(cls, value: str) -> str:
        if value == "insecure-dev-secret-change-me":
            return value
        if len(value.strip()) < 8:
            raise ValueError("secret_key must be at least 8 characters long")
        return value

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    def sqlalchemy_url(self) -> str:
        """Return a URL SQLAlchemy's async engine can consume directly."""
        if self.database_url.startswith("postgresql://"):
            return self.database_url.replace(
                "postgresql://", "postgresql+asyncpg://", 1
            )
        return self.database_url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance so env parsing happens once."""
    return Settings()
