"""API key issuance and authentication dependency for Snapp URL Shortener."""
import hashlib
import secrets
from datetime import datetime, timezone
from typing import Optional, Protocol

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel


class ApiKeyRecord(Protocol):
    id: int
    key_hash: str
    is_active: bool


class ApiKeyRepository(Protocol):
    """Abstraction over the api_keys table; implemented by the real DB layer."""

    def insert_api_key(self, key_hash: str, created_at: datetime) -> int:
        ...

    def get_by_hash(self, key_hash: str) -> Optional[ApiKeyRecord]:
        ...


class InMemoryApiKeyRepository:
    """Fallback in-memory repository used when no real DB session is wired in."""

    def __init__(self) -> None:
        self._rows: dict[str, dict] = {}
        self._next_id = 1

    def insert_api_key(self, key_hash: str, created_at: datetime) -> int:
        row_id = self._next_id
        self._rows[key_hash] = {"id": row_id, "key_hash": key_hash, "is_active": True}
        self._next_id += 1
        return row_id

    def get_by_hash(self, key_hash: str) -> Optional[dict]:
        return self._rows.get(key_hash)


_default_repository = InMemoryApiKeyRepository()


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def generate_raw_api_key() -> str:
    return f"snapp_{secrets.token_urlsafe(32)}"


class ApiKeyIssuedResponse(BaseModel):
    api_key: str
    key_id: int
    created_at: datetime


router = APIRouter()


@router.post("/register", response_model=ApiKeyIssuedResponse, status_code=status.HTTP_201_CREATED)
def register_api_key() -> ApiKeyIssuedResponse:
    """Issue a brand-new API key. The raw key is returned once and never stored."""
    repository: ApiKeyRepository = _default_repository
    raw_key = generate_raw_api_key()
    key_hash = hash_api_key(raw_key)
    created_at = datetime.now(timezone.utc)
    key_id = repository.insert_api_key(key_hash, created_at)
    return ApiKeyIssuedResponse(api_key=raw_key, key_id=key_id, created_at=created_at)


def get_current_api_key(
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
) -> ApiKeyRecord:
    """FastAPI dependency validating the X-API-Key header on protected routes."""
    if not x_api_key or not x_api_key.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-API-Key header",
            headers={"WWW-Authenticate": "API-Key"},
        )

    repository: ApiKeyRepository = _default_repository
    key_hash = hash_api_key(x_api_key.strip())
    record = repository.get_by_hash(key_hash)

    if record is None or not record.get("is_active", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or inactive API key",
            headers={"WWW-Authenticate": "API-Key"},
        )

    return record


@router.get("/links/{slug}/analytics")
def protected_analytics_probe(slug: str, current_key: ApiKeyRecord = Depends(get_current_api_key)) -> dict:
    """Sample protected route demonstrating dependency usage."""
    return {"slug": slug, "authenticated_key_id": current_key["id"]}
