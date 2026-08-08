from fastapi import FastAPI

from src.middleware.api_key_auth import router as api_key_auth_router
from src.middleware.rate_limiter import router as rate_limiter_router

app = FastAPI(
    title="URL Trust Analyzer API",
    version="0.1.0",
    description="Scores URLs on domain age, SSL validity, and redirect chain risk.",
)

app.include_router(api_key_auth_router, prefix="/secure", tags=["api-key-auth"])
app.include_router(rate_limiter_router, prefix="/ratelimited", tags=["rate-limiter"])


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
