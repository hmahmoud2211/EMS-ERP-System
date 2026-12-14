"""Application settings, read from environment variables (Rule §16: no secrets in code)."""

from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The repository-root .env is shared with Docker Compose. Real environment variables win over it.
_ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ROOT_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    app_environment: Environment = Environment.DEVELOPMENT
    log_level: str = "INFO"

    # Runtime connection as the application role, and the owner connection for migrations (D-045).
    database_url: SecretStr
    database_migration_url: SecretStr
    database_pool_size: int = Field(default=10, ge=1, le=100)
    database_max_overflow: int = Field(default=10, ge=0, le=100)

    redis_url: SecretStr

    readiness_timeout_seconds: float = Field(default=2.0, gt=0, le=30)

    @field_validator("database_url", "database_migration_url")
    @classmethod
    def _require_psycopg_driver(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().startswith("postgresql+psycopg://"):
            msg = "must use the postgresql+psycopg:// scheme"
            raise ValueError(msg)
        return value

    @field_validator("redis_url")
    @classmethod
    def _require_redis_scheme(cls, value: SecretStr) -> SecretStr:
        if urlsplit(value.get_secret_value()).scheme not in {"redis", "rediss"}:
            msg = "must use the redis:// or rediss:// scheme"
            raise ValueError(msg)
        return value

    @field_validator("log_level")
    @classmethod
    def _normalize_log_level(cls, value: str) -> str:
        level = value.upper()
        if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            msg = "must be DEBUG, INFO, WARNING, ERROR, or CRITICAL"
            raise ValueError(msg)
        return level

    @property
    def is_production(self) -> bool:
        return self.app_environment is Environment.PRODUCTION

    @property
    def api_docs_enabled(self) -> bool:
        """Swagger UI and OpenAPI are served outside production only (API_CONVENTIONS §16)."""
        return not self.is_production

    @property
    def database_app_role(self) -> str:
        """The application role: the user in DATABASE_URL. Migrations grant privileges to it."""
        username = urlsplit(self.database_url.get_secret_value()).username
        if not username:
            msg = "DATABASE_URL must include a user name"
            raise ValueError(msg)
        return username


@lru_cache
def get_settings() -> Settings:
    return Settings()
