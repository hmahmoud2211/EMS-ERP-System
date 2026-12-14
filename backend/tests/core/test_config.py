import pytest
from pydantic import ValidationError

from app.core.config import Environment, Settings

VALID = {
    "database_url": "postgresql+psycopg://ems_app:synthetic@localhost:5433/ems_erp",
    "database_migration_url": "postgresql+psycopg://ems_owner:synthetic@localhost:5433/ems_erp",
    "redis_url": "redis://:synthetic@localhost:6379/0",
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
