import pytest
from pydantic import ValidationError

from app.core.config import Environment, Settings

VALID = {
    "database_url": "postgresql+psycopg://ems_app:synthetic@localhost:5433/ems_erp",
    "database_migration_url": "postgresql+psycopg://ems_owner:synthetic@localhost:5433/ems_erp",
    "redis_url": "redis://:synthetic@localhost:6379/0",
    "auth_jwt_keys": "k1:" + "s" * 48,
    "smtp_security": "starttls",
    "data_encryption_keys": "d1:" + "A" * 43,
    "storage_endpoint_url": "https://storage.example.test",
    "storage_access_key_id": "test-key-id",
    "storage_secret_access_key": "synthetic-storage-secret",
}


def make_settings(**overrides: object) -> Settings:
    return Settings.model_validate(VALID | overrides)


def test_reads_the_application_role_from_the_database_url() -> None:
    assert make_settings().database_app_role == "ems_app"


@pytest.mark.parametrize(
    "field", ["database_url", "database_migration_url"], ids=["runtime", "migration"]
)
def test_rejects_database_urls_without_the_psycopg_driver(field: str) -> None:
    with pytest.raises(ValidationError):
        make_settings(**{field: "postgresql://ems_app:synthetic@localhost/ems_erp"})


def test_rejects_a_non_redis_url() -> None:
    with pytest.raises(ValidationError):
        make_settings(redis_url="http://localhost:6379")


def test_normalizes_and_validates_the_log_level() -> None:
    assert make_settings(log_level="debug").log_level == "DEBUG"
    with pytest.raises(ValidationError):
        make_settings(log_level="verbose")


def test_api_docs_are_disabled_in_production_only() -> None:
    assert make_settings(app_environment=Environment.STAGING).api_docs_enabled
    assert not make_settings(app_environment=Environment.PRODUCTION).api_docs_enabled


def test_secrets_never_appear_in_the_settings_repr() -> None:
    assert "synthetic" not in repr(make_settings())
    assert "s" * 48 not in repr(make_settings())


def test_signing_keys_are_required_outside_development_and_tests() -> None:
    for environment in (Environment.STAGING, Environment.PRODUCTION):
        with pytest.raises(ValidationError, match="AUTH_JWT_KEYS is required"):
            make_settings(app_environment=environment, auth_jwt_keys=None)
    for environment in (Environment.DEVELOPMENT, Environment.TEST):
        assert make_settings(app_environment=environment, auth_jwt_keys=None).jwt_signing_keys == ()


def test_parses_signing_keys_with_the_signing_key_first() -> None:
    settings = make_settings(auth_jwt_keys=f"new:{'n' * 48}, old:{'o' * 48}")
    assert settings.jwt_signing_keys == (("new", "n" * 48), ("old", "o" * 48))


@pytest.mark.parametrize(
    "raw",
    ["k1", "k1:short", f":{'s' * 48}", f"bad kid:{'s' * 48}", f"k1:{'a' * 48},k1:{'b' * 48}"],
    ids=["no-secret", "short-secret", "no-kid", "bad-kid", "repeated-kid"],
)
def test_rejects_malformed_signing_keys_without_echoing_them(raw: str) -> None:
    with pytest.raises(ValidationError) as error:
        make_settings(auth_jwt_keys=raw)
    assert raw not in str(error.value)
    assert "sssss" not in str(error.value)
    assert "aaaaa" not in str(error.value)


def test_smtp_must_be_encrypted_outside_development_and_tests() -> None:
    for environment in (Environment.STAGING, Environment.PRODUCTION):
        with pytest.raises(ValidationError, match="SMTP_SECURITY"):
            make_settings(app_environment=environment, smtp_security="none")
        assert make_settings(app_environment=environment, smtp_security="tls")
    for environment in (Environment.DEVELOPMENT, Environment.TEST):
        assert make_settings(app_environment=environment, smtp_security="none")


def test_the_smtp_password_never_appears_in_the_settings_repr() -> None:
    settings = make_settings(smtp_username="relay", smtp_password="synthetic-smtp-secret")
    assert "synthetic-smtp-secret" not in repr(settings)


@pytest.mark.parametrize("missing", ["storage_access_key_id", "storage_secret_access_key"])
def test_deployments_need_storage_credentials(missing: str) -> None:
    for environment in (Environment.STAGING, Environment.PRODUCTION):
        with pytest.raises(ValidationError, match=missing.upper()):
            make_settings(app_environment=environment, **{missing: None})
    assert make_settings(**{missing: None}).storage_credentials is None


def test_deployments_hand_out_https_file_urls_only() -> None:
    inside = {"storage_endpoint_url": "http://minio:9000"}
    for environment in (Environment.STAGING, Environment.PRODUCTION):
        with pytest.raises(ValidationError, match="https://"):
            make_settings(app_environment=environment, **inside)
        public = make_settings(
            app_environment=environment,
            storage_public_endpoint_url="https://files.example.test",
            **inside,
        )
        assert public.storage_public_url == "https://files.example.test"
    assert make_settings(**inside).storage_public_url == "http://minio:9000"


def test_the_storage_secret_never_appears_in_the_settings_repr() -> None:
    settings = make_settings()
    assert settings.storage_credentials == ("test-key-id", "synthetic-storage-secret")
    assert "synthetic-storage-secret" not in repr(settings)
