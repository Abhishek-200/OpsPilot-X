"""Unit tests for opspilot.compiler.parser.Parser."""

from __future__ import annotations

import pytest

from opspilot.compiler.ast_nodes import ContainerDecl, ServerDecl
from opspilot.compiler.errors import ParserError
from opspilot.compiler.lexer import Lexer
from opspilot.compiler.parser import Parser


def parse(source: str):
    tokens = Lexer(source).tokenize()
    return Parser(tokens, source).parse()


def test_parses_project_declaration() -> None:
    program = parse('project "Production"')
    assert program.project is not None
    assert program.project.name == "Production"


def test_parses_server_block() -> None:
    program = parse('server web1 { os ubuntu\n ip "10.0.1.10" }')
    servers = program.servers
    assert len(servers) == 1
    server: ServerDecl = servers[0]
    assert server.name == "web1"
    assert server.os == "ubuntu"
    assert server.ip == "10.0.1.10"


def test_parses_container_block_with_all_properties() -> None:
    source = """
    container api {
      image "python:3.12"
      port 8000
      replicas 3
      command "python main.py"
      env APP_ENV: "production"
      depends_on [redis, postgres]
    }
    """
    program = parse(source)
    containers = program.containers
    assert len(containers) == 1
    c: ContainerDecl = containers[0]
    assert c.name == "api"
    assert c.image == "python:3.12"
    assert c.port == 8000
    assert c.replicas == 3
    assert c.command == "python main.py"
    assert c.env == {"APP_ENV": "production"}
    assert c.depends_on == ["redis", "postgres"]


def test_container_default_replicas_is_one() -> None:
    program = parse('container api { image "python:3.12" }')
    assert program.containers[0].replicas == 1


def test_parses_network_volume_service_deploy() -> None:
    program = parse("network backend\nvolume db-data\nservice api\ndeploy api")
    assert program.networks[0].name == "backend"
    assert program.volumes[0].name == "db-data"
    assert program.services[0].target == "api"
    assert program.deployments[0].target == "api"


def test_parses_full_example_program() -> None:
    source = """
    project "Production"

    server web1 {
      os ubuntu
      ip "10.0.1.10"
    }

    container api {
      image "python:3.12"
      port 8000
      replicas 3
    }

    container redis {
      image "redis:7"
      port 6379
    }

    network backend
    volume db-data
    service api
    deploy api
    """
    program = parse(source)
    assert program.project.name == "Production"
    assert len(program.servers) == 1
    assert len(program.containers) == 2
    assert len(program.networks) == 1
    assert len(program.volumes) == 1
    assert len(program.services) == 1
    assert len(program.deployments) == 1


def test_missing_closing_brace_raises() -> None:
    with pytest.raises(ParserError):
        parse('container api { image "python:3.12"')


def test_unknown_top_level_token_raises() -> None:
    with pytest.raises(ParserError):
        parse("banana 42")


def test_unknown_container_property_raises() -> None:
    with pytest.raises(ParserError):
        parse('container api { bogus "value" }')


def test_unknown_server_property_raises() -> None:
    with pytest.raises(ParserError):
        parse("server web1 { bogus value }")
