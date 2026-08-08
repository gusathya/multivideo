"""Redis-backed response cache keyed by normalized URL."""
import json
import logging
from typing import Any, Awaitable, Callable, Optional, Protocol
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

import redis.asyncio as redis

logger = logging.getLogger(__name__)

MAX_TTL_SECONDS = 6 * 3600
MIN_TTL_SECONDS = 1
DEFAULT_TTL_SECONDS = 3600


class CacheError(Exception):
    """Raised for invalid cache usage (bad input), not for backend outages."""


class AsyncRedisLike(Protocol):
    async def get(self, name: str) -> Optional[bytes]: ...
    async def set(self, name: str, value: str, ex: int) -> Any: ...


def normalize_url(url: str) -> str:
    if not isinstance(url, str) or not url.strip():
        raise CacheError("url must be a non-empty string")
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise CacheError(f"invalid URL for cache key: {url!r}")
    netloc = parts.netloc.lower()
    path = parts.path.rstrip("/") or "/"
    query_pairs = sorted(parse_qsl(parts.query, keep_blank_values=True))
    normalized_query = urlencode(query_pairs)
    return urlunsplit((parts.scheme, netloc, path, normalized_query, ""))


def _validate_ttl(ttl_seconds: int) -> int:
    if not isinstance(ttl_seconds, int) or isinstance(ttl_seconds, bool):
        raise CacheError("ttl_seconds must be an int")
    if not (MIN_TTL_SECONDS <= ttl_seconds <= MAX_TTL_SECONDS):
        raise CacheError(
            f"ttl_seconds must be between {MIN_TTL_SECONDS} and {MAX_TTL_SECONDS}"
        )
    return ttl_seconds


class ResponseCache:
    """Thin wrapper around a redis client for short-TTL JSON response caching."""

    def __init__(self, client: AsyncRedisLike, default_ttl_seconds: int = DEFAULT_TTL_SECONDS,
                 key_prefix: str = "analyze:") -> None:
        self._client = client
        self._default_ttl = _validate_ttl(default_ttl_seconds)
        self._key_prefix = key_prefix

    def _build_key(self, url: str) -> str:
        return f"{self._key_prefix}{normalize_url(url)}"

    async def get(self, url: str) -> Optional[dict]:
        key = self._build_key(url)
        try:
            raw = await self._client.get(key)
        except redis.RedisError as exc:
            logger.warning("cache get failed for key=%s: %s", key, exc)
            return None
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError) as exc:
            logger.warning("cache value corrupt for key=%s: %s", key, exc)
            return None

    async def set(self, url: str, value: dict, ttl_seconds: Optional[int] = None) -> bool:
        if not isinstance(value, dict):
            raise CacheError("value must be a dict (JSON-serializable response body)")
        ttl = _validate_ttl(ttl_seconds if ttl_seconds is not None else self._default_ttl)
        key = self._build_key(url)
        try:
            payload = json.dumps(value)
        except (TypeError, ValueError) as exc:
            raise CacheError(f"value is not JSON-serializable: {exc}") from exc
        try:
            await self._client.set(key, payload, ex=ttl)
            return True
        except redis.RedisError as exc:
            logger.warning("cache set failed for key=%s: %s", key, exc)
            return False

    async def get_or_set(self, url: str, compute_fn: Callable[[], Awaitable[dict]],
                          ttl_seconds: Optional[int] = None) -> dict:
        cached = await self.get(url)
        if cached is not None:
            return cached
        fresh = await compute_fn()
        await self.set(url, fresh, ttl_seconds)
        return fresh
