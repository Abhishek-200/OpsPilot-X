"""Compiler service layer for the FastAPI backend.

Wraps the exact same `opspilot.compiler.*` and `opspilot.generators.*`
modules used by the CLI, translating their exceptions/results into the
Pydantic schemas defined in :mod:`backend.app.models.schemas`. This is the
*only* place in the backend that imports the compiler directly, so the
route handlers stay thin and there is a single source of truth for how a
diagnostic becomes JSON.
"""

from __future__ import annotations

from opspilot.compiler.errors import OpsPilotError
from opspilot.compiler.lexer import Lexer
from opspilot.compiler.parser import Parser
from opspilot.compiler.semantic import SemanticAnalyzer, SymbolTable
from opspilot.generators.facade import generate_all

from app.models.schemas import (
    CompileResponse,
    ContainerSummary,
    Diagnostic,
    GenerateResponse,
    ServerSummary,
    ValidateResponse,
)


class CompilationResult:
    """Internal result of running the pipeline: either a table or errors."""

    def __init__(self, table: SymbolTable | None, errors: list[OpsPilotError]) -> None:
        self.table = table
        self.errors = errors

    @property
    def valid(self) -> bool:
        return self.table is not None and not self.errors


def _diagnostic_from_error(error: OpsPilotError) -> Diagnostic:
    payload = error.to_dict()
    return Diagnostic(
        type=str(payload["type"]),
        message=str(payload["message"]),
        line=payload["line"],
        column=payload["column"],
        source_line=payload["source_line"],
        formatted=str(payload["formatted"]),
    )


def run_pipeline(source: str) -> CompilationResult:
    """Run lexer -> parser -> semantic analysis, collecting all diagnostics.

    Unlike :func:`opspilot.runtime.cli.compile_source`, this collects every
    semantic error (via the analyzer's ``errors`` list) rather than only
    the first, so the API -- and therefore the Monaco editor's live-error
    markers -- can surface a complete picture in one round trip.
    """

    try:
        tokens = Lexer(source).tokenize()
    except OpsPilotError as exc:
        return CompilationResult(None, [exc])

    try:
        program = Parser(tokens, source).parse()
    except OpsPilotError as exc:
        return CompilationResult(None, [exc])

    analyzer = SemanticAnalyzer(program)
    try:
        table = analyzer.analyze()
    except OpsPilotError:
        return CompilationResult(None, list(analyzer.errors))

    return CompilationResult(table, [])


def validate(source: str) -> ValidateResponse:
    """Run the pipeline and return a validate-only response."""

    result = run_pipeline(source)
    return ValidateResponse(
        valid=result.valid,
        diagnostics=[_diagnostic_from_error(e) for e in result.errors],
    )


def compile_and_summarize(source: str) -> CompileResponse:
    """Run the pipeline and return a full resolved-symbol summary."""

    result = run_pipeline(source)
    diagnostics = [_diagnostic_from_error(e) for e in result.errors]

    if result.table is None:
        return CompileResponse(valid=False, diagnostics=diagnostics)

    table = result.table
    return CompileResponse(
        valid=True,
        project_name=table.project_name,
        servers=[
            ServerSummary(name=name, os=s.os, ip=s.ip) for name, s in table.servers.items()
        ],
        containers=[
            ContainerSummary(
                name=name,
                image=c.image,
                port=c.port,
                replicas=c.replicas,
                env=c.env,
                command=c.command,
                depends_on=c.depends_on,
            )
            for name, c in table.containers.items()
        ],
        networks=list(table.networks.keys()),
        volumes=list(table.volumes.keys()),
        services=list(table.services),
        deployments=list(table.deployments),
        diagnostics=diagnostics,
    )


def generate_artifacts(source: str) -> GenerateResponse:
    """Run the pipeline and, on success, generate every infra artifact."""

    result = run_pipeline(source)
    diagnostics = [_diagnostic_from_error(e) for e in result.errors]

    if result.table is None:
        return GenerateResponse(valid=False, diagnostics=diagnostics)

    files = generate_all(result.table)
    return GenerateResponse(valid=True, files=files, diagnostics=diagnostics)
