"""Pydantic schemas shared across the OpsPilot X FastAPI backend.

Kept in one module so request/response shapes are a single source of
truth for both the route handlers and the auto-generated OpenAPI docs
that the frontend (Module 4) will be built against.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class CompileRequest(BaseModel):
    """Request body for /api/validate and /api/compile."""

    source: str = Field(
        ...,
        min_length=1,
        description="Raw OpsPilot DSL source text.",
        examples=['project "Demo"\ncontainer api { image "python:3.12" port 8000 }'],
    )


class Diagnostic(BaseModel):
    """A single lexer/parser/semantic error, serialized for the client."""

    type: str
    message: str
    line: int | None = None
    column: int | None = None
    source_line: str | None = None
    formatted: str


class ValidateResponse(BaseModel):
    """Response body for /api/validate."""

    valid: bool
    diagnostics: list[Diagnostic] = Field(default_factory=list)


class ContainerSummary(BaseModel):
    """A resolved container, as returned in /api/compile responses."""

    name: str
    image: str | None
    port: int | None
    replicas: int
    env: dict[str, str]
    command: str | None
    depends_on: list[str]


class ServerSummary(BaseModel):
    """A resolved server, as returned in /api/compile responses."""

    name: str
    os: str | None
    ip: str | None


class CompileResponse(BaseModel):
    """Response body for /api/compile: a resolved-symbol summary."""

    valid: bool
    project_name: str | None = None
    servers: list[ServerSummary] = Field(default_factory=list)
    containers: list[ContainerSummary] = Field(default_factory=list)
    networks: list[str] = Field(default_factory=list)
    volumes: list[str] = Field(default_factory=list)
    services: list[str] = Field(default_factory=list)
    deployments: list[str] = Field(default_factory=list)
    diagnostics: list[Diagnostic] = Field(default_factory=list)


class GenerateResponse(BaseModel):
    """Response body for /api/generate: every infrastructure artifact."""

    valid: bool
    files: dict[str, str] = Field(default_factory=dict)
    diagnostics: list[Diagnostic] = Field(default_factory=list)


class ExplainErrorRequest(BaseModel):
    """Request body for /api/ai/explain-error."""

    source: str = Field(..., min_length=1, description="The OpsPilot DSL source.")
    error_message: str = Field(
        ..., min_length=1, description="The raw diagnostic message to explain."
    )


class ExplainErrorResponse(BaseModel):
    """Response body for /api/ai/explain-error."""

    explanation: str
    suggested_fix: str | None = None


class GenerateDslRequest(BaseModel):
    """Request body for /api/ai/generate-dsl."""

    description: str = Field(
        ...,
        min_length=1,
        description="Plain-English description of the desired infrastructure.",
    )


class GenerateDslResponse(BaseModel):
    """Response body for /api/ai/generate-dsl."""

    dsl_source: str
    valid: bool
    diagnostics: list[Diagnostic] = Field(default_factory=list)
