"""AI API routes: /api/ai/explain-error, /api/ai/generate-dsl."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    ExplainErrorRequest,
    ExplainErrorResponse,
    GenerateDslRequest,
    GenerateDslResponse,
)
from app.services import ai_service
from app.services.ai_service import AIServiceError

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.post("/explain-error", response_model=ExplainErrorResponse)
async def explain_error(request: ExplainErrorRequest) -> ExplainErrorResponse:
    """Explain a compiler diagnostic in plain English with a suggested fix."""

    try:
        return await ai_service.explain_error(request.source, request.error_message)
    except AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/generate-dsl", response_model=GenerateDslResponse)
async def generate_dsl(request: GenerateDslRequest) -> GenerateDslResponse:
    """Generate OpsPilot DSL from a plain-English infrastructure description."""

    try:
        return await ai_service.generate_dsl_from_description(request.description)
    except AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
