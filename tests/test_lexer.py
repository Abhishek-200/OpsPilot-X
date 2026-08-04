"""Unit tests for opspilot.compiler.lexer.Lexer."""

from __future__ import annotations

import pytest

from opspilot.compiler.errors import LexerError
from opspilot.compiler.lexer import Lexer
from opspilot.compiler.tokens import TokenType


def token_types(source: str) -> list[TokenType]:
    return [t.type for t in Lexer(source).tokenize()]


def test_empty_source_yields_only_eof() -> None:
    assert token_types("") == [TokenType.EOF]


def test_project_declaration() -> None:
    types = token_types('project "Production"')
    assert types == [TokenType.PROJECT, TokenType.STRING, TokenType.EOF]


def test_string_literal_value() -> None:
    tokens = Lexer('ip "10.0.1.10"').tokenize()
    assert tokens[1].type == TokenType.STRING
    assert tokens[1].literal == "10.0.1.10"


def test_number_literal_int() -> None:
    tokens = Lexer("port 8000").tokenize()
    assert tokens[1].type == TokenType.NUMBER
    assert tokens[1].literal == 8000
    assert isinstance(tokens[1].literal, int)


def test_number_literal_float() -> None:
    tokens = Lexer("replicas 2.5").tokenize()
    assert tokens[1].literal == 2.5
    assert isinstance(tokens[1].literal, float)


def test_keywords_classified_correctly() -> None:
    types = token_types("server container network volume service deploy os ip image port replicas")
    expected = [
        TokenType.SERVER,
        TokenType.CONTAINER,
        TokenType.NETWORK,
        TokenType.VOLUME,
        TokenType.SERVICE,
        TokenType.DEPLOY,
        TokenType.OS,
        TokenType.IP,
        TokenType.IMAGE,
        TokenType.PORT,
        TokenType.REPLICAS,
        TokenType.EOF,
    ]
    assert types == expected


def test_identifier_not_keyword() -> None:
    tokens = Lexer("web1").tokenize()
    assert tokens[0].type == TokenType.IDENT
    assert tokens[0].literal == "web1"


def test_braces_and_brackets() -> None:
    types = token_types("{ } [ ] , :")
    assert types == [
        TokenType.LBRACE,
        TokenType.RBRACE,
        TokenType.LBRACKET,
        TokenType.RBRACKET,
        TokenType.COMMA,
        TokenType.COLON,
        TokenType.EOF,
    ]


def test_comments_are_ignored() -> None:
    types = token_types('# a comment\nproject "X" # trailing comment')
    assert types == [TokenType.PROJECT, TokenType.STRING, TokenType.EOF]


def test_unterminated_string_raises() -> None:
    with pytest.raises(LexerError):
        Lexer('ip "10.0.1.10').tokenize()


def test_unexpected_character_raises() -> None:
    with pytest.raises(LexerError):
        Lexer("container api $ {}").tokenize()


def test_line_and_column_tracking() -> None:
    tokens = Lexer("project \"X\"\nserver web1 {}").tokenize()
    server_token = next(t for t in tokens if t.type == TokenType.SERVER)
    assert server_token.line == 2
    assert server_token.column == 1
