import pytest

from src.core.config import Settings, get_settings


def test_default_settings_are_valid_and_reasonable():
    settings = Settings()
    assert settings.app_name == "snapp-url-shortener"
    assert settings.database_url.startswith("postgresql+asyncpg://")
    assert settings.redis_url.startswith("redis://")
    assert settings.rate_limit_per_minute >= 1
    assert settings.is_production is False


def test_settings_read_from_environment_variables(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("SECRET_KEY", "a-real-production-secret")
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql://user:pass@db:5432/snapp_prod"
    )
    monkeypatch.setenv("REDIS_URL", "redis://cache:6379/1")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "120")

    settings = Settings()

    assert settings.is_production is True
    assert settings.secret_key == "a-real-production-secret"
    assert settings.database_url == "postgresql://user:pass@db:5432/snapp_prod"
    assert settings.redis_url == "redis://cache:6379/1"
    assert settings.rate_limit_per_minute == 120
    assert settings.sqlalchemy_url().startswith("postgresql+asyncpg://")


def test_invalid_database_url_raises_validation_error():
    with pytest.raises(Exception):
        Settings(database_url="mysql://user:pass@db:3306/snapp")


def test_invalid_redis_url_raises_validation_error():
    with pytest.raises(Exception):
        Settings(redis_url="http://cache:6379")


def test_short_secret_key_raises_validation_error():
    with pytest.raises(Exception):
        Settings(secret_key="short")


def test_get_settings_is_cached_singleton():
    first = get_settings()
    second = get_settings()
    assert first is second
