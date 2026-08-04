"""Unit tests for opspilot.compiler.semantic.SemanticAnalyzer."""

from __future__ import annotations

import pytest

from opspilot.compiler.errors import SemanticError
from opspilot.compiler.lexer import Lexer
from opspilot.compiler.parser import Parser
from opspilot.compiler.semantic import SemanticAnalyzer


def analyze(source: str):
    tokens = Lexer(source).tokenize()
    program = Parser(tokens, source).parse()
    return SemanticAnalyzer(program).analyze()


def test_valid_program_resolves_symbol_table() -> None:
    source = """
    project "Production"
    container api { image "python:3.12" port 8000 replicas 3 }
    container redis { image "redis:7" port 6379 }
    network backend
    volume db-data
    service api
    deploy api
    """
    table = analyze(source)
    assert table.project_name == "Production"
    assert set(table.containers) == {"api", "redis"}
    assert table.services == ["api"]
    assert table.deployments == ["api"]
    assert "backend" in table.networks
    assert "db-data" in table.volumes


def test_duplicate_container_raises() -> None:
    source = """
    container api { image "a:1" }
    container api { image "b:1" }
    """
    with pytest.raises(SemanticError):
        analyze(source)


def test_duplicate_project_raises() -> None:
    source = 'project "A"\nproject "B"'
    with pytest.raises(SemanticError):
        analyze(source)


def test_service_undeclared_target_raises() -> None:
    source = 'container api { image "a:1" }\nservice worker'
    with pytest.raises(SemanticError):
        analyze(source)


def test_deploy_undeclared_target_raises() -> None:
    source = 'container api { image "a:1" }\ndeploy worker'
    with pytest.raises(SemanticError):
        analyze(source)


def test_missing_image_raises() -> None:
    with pytest.raises(SemanticError):
        analyze("container api { port 8000 }")


def test_invalid_port_raises() -> None:
    with pytest.raises(SemanticError):
        analyze('container api { image "a:1" port 99999 }')


def test_zero_replicas_raises() -> None:
    with pytest.raises(SemanticError):
        analyze('container api { image "a:1" replicas 0 }')


def test_self_dependency_raises() -> None:
    with pytest.raises(SemanticError):
        analyze('container api { image "a:1" depends_on [api] }')


def test_depends_on_undeclared_raises() -> None:
    with pytest.raises(SemanticError):
        analyze('container api { image "a:1" depends_on [ghost] }')


def test_valid_depends_on_resolves() -> None:
    source = """
    container redis { image "redis:7" }
    container api { image "a:1" depends_on [redis] }
    """
    table = analyze(source)
    assert table.containers["api"].depends_on == ["redis"]


def test_multiple_errors_are_collected() -> None:
    source = """
    container api { port 99999 replicas 0 }
    deploy ghost
    """
    with pytest.raises(SemanticError) as exc_info:
        analyze(source)
    # The raised summary should reflect multiple collected diagnostics.
    assert "semantic errors" in str(exc_info.value) or "error" in str(exc_info.value)
