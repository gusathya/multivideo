"""Tests for per-API-key token bucket rate limiting."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch

from src.middleware.rate_limiter import (
    AnalyzeRequest,
    TokenBucketRateLimiter,
    router,
)

app = FastAPI()
app.include_router(router)
client = TestClient(app)


def _make_fake_redis(script_return: int):
    fake_redis = MagicMock()
    fake_redis.register_script.return_value = AsyncMock(return_value=script_return)
    return fake_redis


@pytest.mark.asyncio
async def test_allow_request_true_when_tokens_available():
    fake_redis = _make_fake_redis(1)
    limiter = TokenBucketRateLimiter(fake_redis, requests_per_minute=500)
    assert await limiter.allow_request("valid-api-key-123") is True


@pytest.mark.asyncio
async def test_allow_request_false_when_bucket_empty():
    fake_redis = _make_fake_redis(0)
    limiter = TokenBucketRateLimiter(fake_redis, requests_per_minute=500)
    assert await limiter.allow_request("valid-api-key-123") is False


@pytest.mark.asyncio
async def test_allow_request_rejects_empty_api_key():
    fake_redis = _make_fake_redis(1)
    limiter = TokenBucketRateLimiter(fake_redis, requests_per_minute=500)
    with pytest.raises(ValueError):
        await limiter.allow_request("")


def test_analyze_request_rejects_invalid_url_scheme():
    with pytest.raises(ValueError):
        AnalyzeRequest(url="ftp://example.com")


def test_constructor_rejects_non_positive_quota():
    fake_redis = _make_fake_redis(1)
    with pytest.raises(ValueError):
        TokenBucketRateLimiter(fake_redis, requests_per_minute=0)


def test_endpoint_returns_401_when_api_key_missing():
    response = client.post("/analyze", json={"url": "https://example.com"})
    assert response.status_code == 401


def test_endpoint_returns_429_when_rate_limited():
    with patch("src.middleware.rate_limiter.redis.Redis") as mock_redis_cls:
        mock_redis_cls.return_value = _make_fake_redis(0)
        response = client.post(
            "/analyze",
            json={"url": "https://example.com"},
            headers={"X-API-Key": "valid-api-key-123"},
        )
        assert response.status_code == 429


def test_endpoint_returns_200_when_allowed():
    with patch("src.middleware.rate_limiter.redis.Redis") as mock_redis_cls:
        mock_redis_cls.return_value = _make_fake_redis(1)
        response = client.post(
            "/analyze",
            json={"url": "https://example.com"},
            headers={"X-API-Key": "valid-api-key-123"},
        )
        assert response.status_code == 200
        assert response.json()["status"] == "accepted"
