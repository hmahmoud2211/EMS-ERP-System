"""Application settings, read from environment variables (Rule §16: no secrets in code)."""

from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Final
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.keys import parse_encryption_keys, parse_signing_keys

# The repository-root .env is shared with Docker Compose. Real environment variables win over it.
_ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


_MIB: Final = 1_048_576
# A semantic version such as 1.4.0 or 1.4.0-beta.2 (X-Client-Version, API_CONVENTIONS §1).
SEMVER_PATTERN: Final = r"^\d{1,6}\.\d{1,6}\.\d{1,6}(?:[-+][0-9A-Za-z.-]{1,40})?$"


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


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
    # The largest request body the API reads (SECURITY §10). Files go to storage directly.
    request_body_max_bytes: int = Field(default=1_048_576, ge=16_384, le=33_554_432)

    # Access-token signing keys (SECURITY §3.3): `kid:secret` pairs separated by commas. The first
    # signs; the others only verify, during a rotation. Required in staging and production. In
    # development and tests a random key is used, so tokens end when the process restarts.
    auth_jwt_keys: SecretStr | None = None
    auth_jwt_issuer: str = "ems-erp"
    auth_jwt_audience: str = "ems-erp-api"
    auth_access_token_minutes: int = Field(default=15, ge=5, le=60)
    # Re-authentication window for sensitive actions (SECURITY §3.7, step-up).
    auth_step_up_minutes: int = Field(default=5, ge=1, le=15)
    # The issuer shown in authenticator apps.
    mfa_issuer: str = Field(default="EMS ERP", min_length=1, max_length=40)
    # Application-level encryption keys for secrets such as TOTP seeds (SECURITY §8): `kid:key`
    # pairs, each key 32 random bytes in base64url; the first encrypts. Required in staging and
    # production. Without it, development and tests use a random key per process.
    data_encryption_keys: SecretStr | None = None
    # Argon2id cost (SECURITY §3.1). The lower bounds are the OWASP baseline (19 MiB, t=2, p=1).
    password_hash_time_cost: int = Field(default=3, ge=2, le=10)
    password_hash_memory_kib: int = Field(default=65536, ge=19456, le=1_048_576)
    password_hash_parallelism: int = Field(default=4, ge=1, le=16)
    # Redis rate limits (API_CONVENTIONS §18). Only tests that don't exercise them turn them off.
    rate_limits_enabled: bool = True
    # Prefixes the Redis keys and channels (rate limits, the configuration cache, live updates)
    # when several deployments, or test runs, share one Redis.
    rate_limit_namespace: str = Field(default="", pattern=r"^[a-z0-9-]{0,32}$")

    # The oldest app versions the API still serves, per platform (API_CONVENTIONS §1, D-074). An
    # older app gets `426 client_upgrade_required`. Unset: every version is served.
    client_min_version_ios: str | None = Field(default=None, pattern=SEMVER_PATTERN)
    client_min_version_android: str | None = Field(default=None, pattern=SEMVER_PATTERN)

    # The worker (D-087). Beat polls the outbox every `outbox_poll_seconds`, and each poll hands at
    # most `outbox_batch_size` events to their handlers. A failing event is retried with backoff
    # and left `failed` after `outbox_max_attempts`. Dispatched events are deleted after
    # `outbox_retention_days`.
    outbox_poll_seconds: float = Field(default=5.0, ge=1, le=300)
    outbox_batch_size: int = Field(default=100, ge=1, le=1000)
    outbox_max_attempts: int = Field(default=10, ge=1, le=50)
    outbox_retention_days: int = Field(default=7, ge=1, le=365)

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

    # Private S3-compatible object storage (D-092). Development uses the Docker Compose MinIO. The
    # app reaches storage at the public endpoint, when it isn't the one the API uses.
    storage_endpoint_url: str = "http://localhost:9010"
    storage_public_endpoint_url: str | None = None
    storage_region: str = "us-east-1"
    storage_bucket: str = Field(default="ems-erp", pattern=r"^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$")
    storage_access_key_id: str | None = None
    storage_secret_access_key: SecretStr | None = None
    storage_timeout_seconds: float = Field(default=10.0, gt=0, le=60)
    # The largest file of each category (API_CONVENTIONS §11).
    file_max_image_bytes: int = Field(default=10 * _MIB, ge=_MIB, le=50 * _MIB)
    file_max_document_bytes: int = Field(default=25 * _MIB, ge=_MIB, le=200 * _MIB)
    file_max_drawing_bytes: int = Field(default=100 * _MIB, ge=_MIB, le=500 * _MIB)
    # The ClamAV daemon, for organizations that scan their uploads (`documents.malware_scan`).
    clamav_host: str | None = None
    clamav_port: int = Field(default=3310, ge=1, le=65535)
    clamav_timeout_seconds: float = Field(default=60.0, gt=0, le=600)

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

    @field_validator("data_encryption_keys")
    @classmethod
    def _check_encryption_keys(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None:
            parse_encryption_keys(value.get_secret_value())
        return value

    @property
    def encryption_keys(self) -> tuple[tuple[str, bytes], ...]:
        """`(kid, key)` pairs, the encrypting key first; empty when none is configured."""
        if self.data_encryption_keys is None:
            return ()
        return parse_encryption_keys(self.data_encryption_keys.get_secret_value())

    @property
    def jwt_signing_keys(self) -> tuple[tuple[str, str], ...]:
        """`(kid, secret)` pairs, the signing key first; empty when none is configured."""
        if self.auth_jwt_keys is None:
            return ()
        return parse_signing_keys(self.auth_jwt_keys.get_secret_value())

    @model_validator(mode="after")
    def _require_production_settings(self) -> Settings:
        deployed = self.app_environment in {Environment.STAGING, Environment.PRODUCTION}
        for setting, value in (
            ("AUTH_JWT_KEYS", self.auth_jwt_keys),
            ("DATA_ENCRYPTION_KEYS", self.data_encryption_keys),
            ("STORAGE_ACCESS_KEY_ID", self.storage_access_key_id),
            ("STORAGE_SECRET_ACCESS_KEY", self.storage_secret_access_key),
        ):
            if deployed and value is None:
                msg = f"{setting} is required in staging and production"
                raise ValueError(msg)
        if deployed and self.smtp_security is SmtpSecurity.NONE:
            msg = "SMTP_SECURITY must be starttls or tls in staging and production"
            raise ValueError(msg)
        # The URLs the app gets: files travel over HTTPS, like everything else (SECURITY §8).
        if deployed and not self.storage_public_url.startswith("https://"):
            msg = "The storage endpoint the app uses must be https:// in staging and production"
            raise ValueError(msg)
        return self

    @property
    def storage_public_url(self) -> str:
        return self.storage_public_endpoint_url or self.storage_endpoint_url

    @property
    def storage_credentials(self) -> tuple[str, str] | None:
        if self.storage_access_key_id is None or self.storage_secret_access_key is None:
            return None
        return self.storage_access_key_id, self.storage_secret_access_key.get_secret_value()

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
