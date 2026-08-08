"""Per-API-key rate limiting via a Redis-backed token bucket algorithm."""
from __future__ import annotations

import time
from typing import Optional, Protocol

import redis.asyncio as redis
from fastapi import APIRouter, Header, HTTPException, status
from pydantic import BaseModel, Field, field_validator

DEFAULT_REQUESTS_PER_MINUTE = 500
BUCKET_WINDOW_SECONDS = 60.0

_TOKEN_BUCKET_LUA = """
local tokens_key = KEYS[1]
local ts_key = KEYS[2]
local capacity = tonumber(ARGV[1])
local refill_rate = tonumber(ARGV[2])
local now = tonumber(ARGV[3])
local cost = tonumber(ARGV[4])
local tokens = tonumber(redis.call('get', tokens_key)) or capacity
local last = tonumber(redis.call('get', ts_key)) or now
local delta = math.max(0, now - last)
local filled = math.min(capacity, tokens + delta * refill_rate)
local allowed = filled >= cost
local remaining = filled
if allowed then remaining = filled - cost end
redis.call('setex', tokens_key, 120, remaining)
redis.call('setex', ts_key, 120, now)
if allowed then return 1 else return 0 end
"""


class RedisClientFactory(Protocol):
    def get_client(self) -> "redis.Redis": ...


class AnalyzeRequest(BaseModel):
    url: str = Field(..., min_length=4, max_length=2048)

    @field_validator("url")
    @classmethod
    def validate_url_scheme(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped.startswith(("http://", "https://")):
            raise ValueError("url must start with http:// or https://")
        return stripped


class TokenBucketRateLimiter:
    """Redis-backed token bucket rate limiter keyed per API key."""

    def __init__(self, redis_client: "redis.Redis", requests_per_minute: int = DEFAULT_REQUESTS_PER_MINUTE):
        if requests_per_minute <= 0:
            raise ValueError("requests_per_minute must be positive")
        self._redis = redis_client
        self._capacity = float(requests_per_minute)
        self._refill_rate = requests_per_minute / BUCKET_WINDOW_SECONDS
        self._script = self._redis.register_script(_TOKEN_BUCKET_LUA)

    async def allow_request(self, api_key: str, cost: float = 1.0) -> bool:
        if not api_key or not isinstance(api_key, str):
            raise ValueError("api_key must be a non-empty string")
        tokens_key = f"ratelimit:{api_key}:tokens"
        ts_key = f"ratelimit:{api_key}:ts"
        try:
            result = await self._script(
                keys=[tokens_key, ts_key],
                args=[self._capacity, self._refill_rate, time.time(), cost],
            )
        except redis.RedisError as exc:
            raise RuntimeError(f"rate limiter backend unavailable: {exc}") from exc
        return bool(int(result))


router = APIRouter()


def _validate_api_key_header(x_api_key: Optional[str]) -> str:
    if not x_api_key or not x_api_key.strip():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing X-API-Key header")
    if len(x_api_key.strip()) < 8:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Malformed API key")
    return x_api_key.strip()


@router.post("/analyze")
async def analyze_url(payload: AnalyzeRequest, x_api_key: Optional[str] = Header(default=None)):
    api_key = _validate_api_key_header(x_api_key)
    redis_client = redis.Redis(host="localhost", port=6379, decode_responses=True)
    limiter = TokenBucketRateLimiter(redis_client, DEFAULT_REQUESTS_PER_MINUTE)
    try:
        allowed = await limiter.allow_request(api_key)
    except RuntimeError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    if not allowed:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Rate limit exceeded, try again shortly")
    return {"url": payload.url, "status": "accepted"}
