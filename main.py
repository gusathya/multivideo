"""Application entry point for Snapp URL Shortener API."""
from fastapi import FastAPI

from src.auth.api_keys import router as api_keys_router

app = FastAPI(title="Snapp URL Shortener API")

app.include_router(api_keys_router, prefix="/api-keys", tags=["api-keys"])


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
