"""API key authentication middleware for the /analyze endpoint.

Validates the X-API-Key header against the api_keys table and rejects
requests with missing, malformed, inactive, or unknown keys via HTTP 401.
"""
import re
from datetime import datetime
from typing import Optional, Protocol, TypedDict

import sqlalchemy as sa
from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, HttpUrl

API_KEY_HEADER_NAME = "X-API-Key"
API_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_\-]{32,128}$")

metadata = sa.MetaData()
api_keys_table = sa.Table(
    "api_keys",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True),
    sa.Column("key_value", sa.String(128), unique=True, nullable=False),
    sa.Column("owner_name", sa.String(255), nullable=False),
    sa.Column("is_active", sa.Boolean, nullable=False, default=True),
    sa.Column("rate_limit_per_minute", sa.Integer, nullable=False, default=60),
    sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
)


class APIKeyRecord(TypedDict):
    id: int
    key_value: str
    owner_name: str
    is_active: bool
    rate_limit_per_minute: int
    revoked_at: Optional[datetime]


class DatabaseConnection(Protocol):
    def execute(self, statement) -> object: ...


def get_db_connection() -> DatabaseConnection:
    """Placeholder dependency; the running app overrides this with a real
    SQLAlchemy connection/session provider (e.g. from src.db)."""
    raise NotImplementedError("Database connection dependency not configured")


def _fetch_api_key_record(conn: DatabaseConnection, api_key: str) -> Optional[APIKeyRecord]:
    try:
        stmt = sa.select(api_keys_table).where(api_keys_table.c.key_value == api_key)
        row = conn.execute(stmt).mappings().first()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to validate API key at this time",
        ) from exc
    if row is None:
        return None
    return APIKeyRecord(**{k: row[k] for k in APIKeyRecord.__annotations__})


async def require_valid_api_key(
    x_api_key: Optional[str] = Header(default=None, alias=API_KEY_HEADER_NAME),
    conn: DatabaseConnection = Depends(get_db_connection),
) -> APIKeyRecord:
    if not x_api_key or not x_api_key.strip():
        raise HTTPException(status_code=401, detail="Missing API key header")
    cleaned = x_api_key.strip()
    if not API_KEY_PATTERN.match(cleaned):
        raise HTTPException(status_code=401, detail="Malformed API key")

    record = _fetch_api_key_record(conn, cleaned)
    if record is None:
        raise HTTPException(status_code=401, detail="Invalid API key")
    if not record["is_active"] or record["revoked_at"] is not None:
        raise HTTPException(status_code=401, detail="API key is inactive or revoked")
    return record


class AnalyzeRequest(BaseModel):
    url: HttpUrl


class AnalyzeResponse(BaseModel):
    score: int
    risk_label: str
    requested_by: str


router = APIRouter()


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_url(
    payload: AnalyzeRequest,
    api_key_record: APIKeyRecord = Depends(require_valid_api_key),
) -> AnalyzeResponse:
    return AnalyzeResponse(
        score=0,
        risk_label="Unscored",
        requested_by=api_key_record["owner_name"],
    )
