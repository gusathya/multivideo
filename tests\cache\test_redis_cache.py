import json
import pytest
from unittest.mock import AsyncMock
import redis.asyncio as redis

from src.cache.redis_cache import (
    ResponseCache,
    CacheError,
    normalize_url,
    MAX_TTL_SECONDS,
)


def make_cache(client=None, **kwargs):
    client = client or AsyncMock()
    return ResponseCache(client, **kwargs), client


def test_normalize_url_deduplicates_equivalent_urls():
    a = normalize_url("HTTPS://Example.com/path/?b=2&a=1")
    b = normalize_url("https://example.com/path?a=1&b=2")
    assert a == b


def test_normalize_url_rejects_invalid_scheme():
    with pytest.raises(CacheError):
        normalize_url("ftp://example.com/file")
    with pytest.raises(CacheError):
        normalize_url("")


@pytest.mark.asyncio
async def test_get_returns_deserialized_hit():
    cache, client = make_cache()
    client.get.return_value = json.dumps({"score": 87}).encode()
    result = await cache.get("https://example.com/analyze")
    assert result == {"score": 87}
    client.get.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_returns_none_on_miss_and_on_redis_error():
    cache, client = make_cache()
    client.get.return_value = None
    assert await cache.get("https://example.com") is None

    client.get.side_effect = redis.RedisError("connection lost")
    assert await cache.get("https://example.com") is None


@pytest.mark.asyncio
async def test_set_validates_input_and_serializes_payload():
    cache, client = make_cache()
    with pytest.raises(CacheError):
        await cache.set("https://example.com", value="not-a-dict")  # type: ignore

    ok = await cache.set("https://example.com", {"risk": "Low"}, ttl_seconds=120)
    assert ok is True
    args, kwargs = client.set.call_args
    assert kwargs["ex"] == 120
    assert json.loads(args[1]) == {"risk": "Low"}


@pytest.mark.asyncio
async def test_set_rejects_out_of_range_ttl():
    cache, client = make_cache()
    with pytest.raises(CacheError):
        await cache.set("https://example.com", {"x": 1}, ttl_seconds=MAX_TTL_SECONDS + 1)
    with pytest.raises(CacheError):
        await cache.set("https://example.com", {"x": 1}, ttl_seconds=0)


@pytest.mark.asyncio
async def test_set_swallows_redis_errors_and_returns_false():
    cache, client = make_cache()
    client.set.side_effect = redis.RedisError("timeout")
    ok = await cache.set("https://example.com", {"x": 1})
    assert ok is False


@pytest.mark.asyncio
async def test_get_or_set_computes_and_caches_on_miss():
    cache, client = make_cache()
    client.get.return_value = None
    compute = AsyncMock(return_value={"score": 42})

    result = await cache.get_or_set("https://example.com/path", compute)

    assert result == {"score": 42}
    compute.assert_awaited_once()
    client.set.assert_awaited_once()
