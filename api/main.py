"""FairAd HTTP API: manifest, sponsored context, settlement (PoI submit)."""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router

# CORS: restrict in production via FAIRAD_CORS_ORIGINS (comma-separated list)
_cors_origins = os.environ.get("FAIRAD_CORS_ORIGINS", "*")
CORS_ORIGINS = [o.strip() for o in _cors_origins.split(",") if o.strip()] or ["*"]

app = FastAPI(
    title="FairAd API",
    description="HTTP wrapper for FairAd: manifest, sponsored context, and settlement.",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)
app.include_router(router, tags=["FairAd"])


@app.get("/health")
def health():
    """Health check for load balancers and monitoring."""
    return {"status": "ok", "protocol": "fairad", "version": "0.1.0"}


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run("api.main:app", host="0.0.0.0", port=8403, reload=True)
