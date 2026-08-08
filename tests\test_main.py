import pytest
from fastapi.testclient import TestClient

from src.main import app, configure_logging, settings

client = TestClient(app)


def test_health_check_returns_ok_status():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["app_name"] == settings.app_name
    assert "timestamp" in body


def test_health_check_response_has_request_id_header():
    response = client.get("/health")
    assert "X-Request-ID" in response.headers
    assert len(response.headers["X-Request-ID"]) > 0


def test_echo_valid_url_returns_200():
    response = client.post("/echo", json={"url": "https://example.com/path"})
    assert response.status_code == 200
    body = response.json()
    assert body["received_url"] == "https://example.com/path"
    assert body["length"] == len("https://example.com/path")


def test_echo_missing_scheme_returns_422():
    response = client.post("/echo", json={"url": "example.com"})
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "validation_error"


def test_echo_too_short_url_returns_422():
    response = client.post("/echo", json={"url": "ht"})
    assert response.status_code == 422


def test_echo_missing_body_field_returns_422():
    response = client.post("/echo", json={})
    assert response.status_code == 422


def test_configure_logging_returns_logger_with_named_channel():
    logger = configure_logging("DEBUG")
    assert logger.name == "url_trust_analyzer"


def test_unknown_route_returns_404():
    response = client.get("/does-not-exist")
    assert response.status_code == 404
