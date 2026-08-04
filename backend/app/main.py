"""OpsPilot X backend entrypoint.

Run locally with:

    uvicorn app.main:app --reload --port 8000

Or via Docker (see backend/Dockerfile).
"""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.ai_routes import router as ai_router
from app.api.compiler_routes import router as compiler_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("opspilot.backend")

app = FastAPI(
    title="OpsPilot X API",
    description="Compile the OpsPilot DevOps DSL into real infrastructure artifacts.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(compiler_router)
app.include_router(ai_router)


@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    """Liveness/readiness probe used by Docker/Kubernetes health checks."""

    return {"status": "ok", "service": "opspilot-x-backend"}


@app.on_event("startup")
def on_startup() -> None:
    logger.info("OpsPilot X backend starting up")
