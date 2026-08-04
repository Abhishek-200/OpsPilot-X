"""Compiler API routes: /api/validate, /api/compile, /api/generate, /api/download."""

from __future__ import annotations

import io
import zipfile

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.models.schemas import CompileRequest, CompileResponse, GenerateResponse, ValidateResponse
from app.services import compiler_service

router = APIRouter(prefix="/api", tags=["compiler"])


@router.post("/validate", response_model=ValidateResponse)
def validate(request: CompileRequest) -> ValidateResponse:
    """Validate OpsPilot DSL source and return every diagnostic found."""

    return compiler_service.validate(request.source)


@router.post("/compile", response_model=CompileResponse)
def compile_source(request: CompileRequest) -> CompileResponse:
    """Compile OpsPilot DSL source and return the resolved symbol summary."""

    return compiler_service.compile_and_summarize(request.source)


@router.post("/generate", response_model=GenerateResponse)
def generate(request: CompileRequest) -> GenerateResponse:
    """Compile OpsPilot DSL source and generate every infrastructure file."""

    return compiler_service.generate_artifacts(request.source)


@router.post("/download")
def download_zip(request: CompileRequest) -> StreamingResponse:
    """Compile and generate artifacts, returning them as a downloadable zip.

    Returns a 200 with a zip stream on success. On compile failure, returns
    the same JSON diagnostics shape as /api/generate but with a 422 status
    so clients can distinguish "here is your zip" from "fix your DSL first".
    """

    result = compiler_service.generate_artifacts(request.source)
    if not result.valid:
        raise HTTPException(status_code=422, detail=[d.model_dump() for d in result.diagnostics])

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for filename, content in result.files.items():
            zf.writestr(filename, content)
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=opspilot-infrastructure.zip"},
    )
