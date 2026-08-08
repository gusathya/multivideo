import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "url-trust-analyzer"
    environment: str = "development"
    log_level: str = "INFO"
    redis_url: str = "redis://localhost:6379/0"
    rate_limit_per_minute: int = 60

    class Config:
        env_prefix = "UTA_"


settings = Settings()


def configure_logging(level: str) -> logging.Logger:
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    return logging.getLogger("url_trust_analyzer")


logger = configure_logging(settings.log_level)

app = FastAPI(
    title="URL Trust Analyzer API",
    version="0.1.0",
    description="Scores URLs on domain age, SSL validity, and redirect chain risk.",
)


class HealthResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    timestamp: str


class EchoRequest(BaseModel):
    url: str = Field(..., min_length=4, max_length=2048)

    @field_validator("url")
    @classmethod
    def must_have_scheme(cls, value: str) -> str:
        normalized = value.strip()
        if not (normalized.startswith("http://") or normalized.startswith("https://")):
            raise ValueError("url must start with http:// or https://")
        return normalized


@app.middleware("http")
async def add_request_context(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start = time.monotonic()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("unhandled_error request_id=%s path=%s", request_id, request.url.path)
        raise
    duration_ms = (time.monotonic() - start) * 1000
    response.headers["X-Request-ID"] = request_id
    logger.info(
        "request_id=%s method=%s path=%s status=%s duration_ms=%.2f",
        request_id, request.method, request.url.path, response.status_code, duration_ms,
    )
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning("validation_error path=%s errors=%s", request.url.path, exc.errors())
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"error": "validation_error", "detail": exc.errors()},
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error("internal_error path=%s error=%s", request.url.path, str(exc))
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "internal_server_error", "detail": "An unexpected error occurred"},
    )


@app.get("/health", response_model=HealthResponse, tags=["infra"])
async def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        environment=settings.environment,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@app.post("/echo", tags=["infra"])
async def echo_url(payload: EchoRequest) -> dict:
    return {"received_url": payload.url, "length": len(payload.url)}
