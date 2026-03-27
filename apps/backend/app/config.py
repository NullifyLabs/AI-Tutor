"""Application configuration using Pydantic Settings."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Environment
    environment: str = "development"
    debug: bool = False
    log_level: str = "info"

    # Database
    database_url: str

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Judge0
    judge0_url: str = "http://localhost:2358"

    # Auth
    auth_secret: str
    auth_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Anthropic
    anthropic_api_key: str

    # CORS
    cors_origins: str = "http://localhost:3000,http://localhost:3001"

    # Rate Limiting
    rate_limit_general: str = "100/minute"
    rate_limit_execution: str = "30/minute"
    rate_limit_tutor_daily: int = 50

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
