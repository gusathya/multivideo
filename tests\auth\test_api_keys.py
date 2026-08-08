import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from fastapi import FastAPI

from src.auth.api_keys import (
    router,
    get_current_api_key,
    hash_api_key,
    _default_repository,
)


@pytest.fixture()
def client():
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def test_register_issues_unique_key_and_stores_hash(client):
    response = client.post("/register")
    assert response.status_code == 201
    body = response.json()
    assert body["api_key"].startswith("snapp_")
    assert isinstance(body["key_id"], int)

    stored_record = _default_repository.get_by_hash(hash_api_key(body["api_key"]))
    assert stored_record is not None
    assert stored_record["key_hash"] != body["api_key"]


def test_two_registrations_produce_different_keys(client):
    first = client.post("/register").json()
    second = client.post("/register").json()
    assert first["api_key"] != second["api_key"]
    assert first["key_id"] != second["key_id"]


def test_protected_route_rejects_missing_key(client):
    response = client.get("/links/abc123/analytics")
    assert response.status_code == 401
    assert response.json()["detail"] == "Missing X-API-Key header"


def test_protected_route_rejects_invalid_key(client):
    response = client.get("/links/abc123/analytics", headers={"X-API-Key": "not-a-real-key"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or inactive API key"


def test_protected_route_accepts_valid_key(client):
    issued = client.post("/register").json()
    response = client.get(
        "/links/abc123/analytics", headers={"X-API-Key": issued["api_key"]}
    )
    assert response.status_code == 200
    assert response.json() == {"slug": "abc123", "authenticated_key_id": issued["key_id"]}


def test_dependency_raises_http_exception_directly_for_blank_header():
    with pytest.raises(HTTPException) as exc_info:
        get_current_api_key(x_api_key="   ")
    assert exc_info.value.status_code == 401
