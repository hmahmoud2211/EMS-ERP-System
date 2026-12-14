"""Application settings, read from environment variables (Rule §16: no secrets in code)."""

import re
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The repository-root .env is shared with Docker Compose. Real environment variables win over it.
_ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


_KEY_ID = re.compile(r"[A-Za-z0-9_-]{1,32}")
# HS256 keys need at least 256 bits; 32 random URL-safe characters carry about 190.
_MIN_SECRET_LENGTH = 43


def parse_signing_keys(raw: str) -> tuple[tuple[str, str], ...]:
    """Parses `kid:secret,kid:secret`. Errors never include a secret."""
    keys: list[tuple[str, str]] = []
    for pair in raw.split(","):
        kid, _, secret = pair.strip().partition(":")
        if not _KEY_ID.fullmatch(kid) or len(secret) < _MIN_SECRET_LENGTH:
            msg = "AUTH_JWT_KEYS must be kid:secret pairs, each secret at least 43 characters"
            raise ValueError(msg)
        keys.append((kid, secret))
    if len({kid for kid, _ in keys}) != len(keys):
        msg = "AUTH_JWT_KEYS has a repeated key id"
        raise ValueError(msg)
    return tuple(keys)


class SmtpSecurity(StrEnum):
    NONE = "none"  # Development and tests only (Mailpit).
    STARTTLS = "starttls"
    TLS = "tls"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ROOT_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        # A startup error must not print a secret, such as a malformed signing key or database URL.
        hide_input_in_errors=True,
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

    # Access-token signing keys (SECURITY §3.3): `kid:secret` pairs separated by commas. The first
    # signs; the others only verify, during a rotation. Required in staging and production. In
    # development and tests a random key is used, so tokens end when the process restarts.
    auth_jwt_keys: SecretStr | None = None
    auth_jwt_issuer: str = "ems-erp"
    auth_jwt_audience: str = "ems-erp-api"
    auth_access_token_minutes: int = Field(default=15, ge=5, le=60)
    # Argon2id cost (SECURITY §3.1). The lower bounds are the OWASP baseline (19 MiB, t=2, p=1).
    password_hash_time_cost: int = Field(default=3, ge=2, le=10)
    password_hash_memory_kib: int = Field(default=65536, ge=19456, le=1_048_576)
    password_hash_parallelism: int = Field(default=4, ge=1, le=16)
    # Redis rate limits (API_CONVENTIONS §18). Only tests that don't exercise them turn them off.
    rate_limits_enabled: bool = True
    # Prefixes the rate-limit keys when several deployments share one Redis.
    rate_limit_namespace: str = Field(default="", pattern=r"^[a-z0-9-]{0,32}$")

    # Outgoing email (D-067). Development and tests use Mailpit, which keeps every message.
    smtp_host: str = "localhost"
    smtp_port: int = Field(default=1025, ge=1, le=65535)
    smtp_security: SmtpSecurity = SmtpSecurity.NONE
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_timeout_seconds: float = Field(default=10.0, gt=0, le=60)
    email_from_address: str = "no-reply@ems-erp.invalid"
    email_from_name: str = "EMS ERP"
    # Where links in emails point: the mobile app's URL scheme or a universal-link domain.
    email_link_base_url: str = "emserp://"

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

    @field_validator("auth_jwt_keys")
    @classmethod
    def _check_signing_keys(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None:
            parse_signing_keys(value.get_secret_value())
        return value

    @property
    def jwt_signing_keys(self) -> tuple[tuple[str, str], ...]:
        """`(kid, secret)` pairs, the signing key first; empty when none is configured."""
        if self.auth_jwt_keys is None:
            return ()
        return parse_signing_keys(self.auth_jwt_keys.get_secret_value())

    @model_validator(mode="after")
    def _require_signing_keys_outside_development(self) -> Settings:
        if self.app_environment in {Environment.STAGING, Environment.PRODUCTION} and (
            self.auth_jwt_keys is None
        ):
            msg = "AUTH_JWT_KEYS is required in staging and production"
            raise ValueError(msg)
        if self.app_environment in {Environment.STAGING, Environment.PRODUCTION} and (
            self.smtp_security is SmtpSecurity.NONE
        ):
            msg = "SMTP_SECURITY must be starttls or tls in staging and production"
            raise ValueError(msg)
        return self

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
