"""Unit tests for the API key authentication middleware on /analyze."""
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.middleware.api_key_auth import (
    API_KEY_HEADER_NAME,
    get_db_connection,
    router,
)

VALID_KEY = "a" * 40


def _make_client(mock_conn: MagicMock) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db_connection] = lambda: mock_conn
    return TestClient(app)


def _mock_conn_returning(row: dict | None) -> MagicMock:
    conn = MagicMock()
    result = MagicMock()
    result.mappings.return_value.first.return_value = row
    conn.execute.return_value = result
    return conn


def test_missing_api_key_header_returns_401():
    client = _make_client(_mock_conn_returning(None))
    response = client.post("/analyze", json={"url": "https://example.com"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Missing API key header"


def test_malformed_api_key_returns_401():
    client = _make_client(_mock_conn_returning(None))
    response = client.post(
        "/analyze",
        json={"url": "https://example.com"},
        headers={API_KEY_HEADER_NAME: "short"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Malformed API key"


def test_unknown_api_key_returns_401():
    client = _make_client(_mock_conn_returning(None))
    response = client.post(
        "/analyze",
        json={"url": "https://example.com"},
        headers={API_KEY_HEADER_NAME: VALID_KEY},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key"


def test_revoked_api_key_returns_401():
    row = {
        "id": 1,
        "key_value": VALID_KEY,
        "owner_name": "acme-corp",
        "is_active": False,
        "rate_limit_per_minute": 60,
        "revoked_at": None,
    }
    client = _make_client(_mock_conn_returning(row))
    response = client.post(
        "/analyze",
        json={"url": "https://example.com"},
        headers={API_KEY_HEADER_NAME: VALID_KEY},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "API key is inactive or revoked"


def test_valid_active_api_key_allows_request():
    row = {
        "id": 2,
        "key_value": VALID_KEY,
        "owner_name": "acme-corp",
        "is_active": True,
        "rate_limit_per_minute": 60,
        "revoked_at": None,
    }
    client = _make_client(_mock_conn_returning(row))
    response = client.post(
        "/analyze",
        json={"url": "https://example.com"},
        headers={API_KEY_HEADER_NAME: VALID_KEY},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["requested_by"] == "acme-corp"


def test_invalid_url_body_returns_422():
    client = _make_client(_mock_conn_returning(None))
    response = client.post(
        "/analyze",
        json={"url": "not-a-url"},
        headers={API_KEY_HEADER_NAME: VALID_KEY},
    )
    assert response.status_code == 422


def test_database_error_returns_503():
    conn = MagicMock()
    conn.execute.side_effect = RuntimeError("connection lost")
    client = _make_client(conn)
    response = client.post(
        "/analyze",
        json={"url": "https://example.com"},
        headers={API_KEY_HEADER_NAME: VALID_KEY},
    )
    assert response.status_code == 503
