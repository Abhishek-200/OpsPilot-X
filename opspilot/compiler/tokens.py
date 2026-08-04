"""Token definitions for the OpsPilot DSL.

This module defines the complete set of token types produced by the
:class:`~opspilot.compiler.lexer.Lexer`, along with the immutable
:class:`Token` value object that carries lexical position information
used for precise diagnostics throughout the compiler pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Any


class TokenType(Enum):
    """Enumeration of every distinct token kind in the OpsPilot DSL."""

    # Literals
    IDENT = auto()
    STRING = auto()
    NUMBER = auto()

    # Top-level declaration keywords
    PROJECT = auto()
    SERVER = auto()
    CONTAINER = auto()
    NETWORK = auto()
    VOLUME = auto()
    SERVICE = auto()
    DEPLOY = auto()

    # Property keywords (used inside server / container blocks)
    OS = auto()
    IP = auto()
    IMAGE = auto()
    PORT = auto()
    REPLICAS = auto()
    ENV = auto()
    COMMAND = auto()
    DEPENDS_ON = auto()

    # Symbols
    LBRACE = auto()
    RBRACE = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    COMMA = auto()
    COLON = auto()

    # Control
    NEWLINE = auto()
    EOF = auto()


#: Reserved words mapped to their token type. Populated here (rather than
#: in keywords.py) to keep the token <-> keyword relationship in a single
#: source of truth; keywords.py re-exports this mapping for CLI/tooling use.
KEYWORDS: dict[str, TokenType] = {
    "project": TokenType.PROJECT,
    "server": TokenType.SERVER,
    "container": TokenType.CONTAINER,
    "network": TokenType.NETWORK,
    "volume": TokenType.VOLUME,
    "service": TokenType.SERVICE,
    "deploy": TokenType.DEPLOY,
    "os": TokenType.OS,
    "ip": TokenType.IP,
    "image": TokenType.IMAGE,
    "port": TokenType.PORT,
    "replicas": TokenType.REPLICAS,
    "env": TokenType.ENV,
    "command": TokenType.COMMAND,
    "depends_on": TokenType.DEPENDS_ON,
}


@dataclass(frozen=True, slots=True)
class Token:
    """A single lexical token with full source position information.

    Attributes:
        type: The classified :class:`TokenType` of this token.
        lexeme: The raw source text that produced this token.
        literal: The parsed literal value (str for STRING/IDENT, int/float
            for NUMBER, ``None`` otherwise).
        line: 1-indexed line number where the token starts.
        column: 1-indexed column number where the token starts.
    """

    type: TokenType
    lexeme: str
    literal: Any
    line: int
    column: int

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Token({self.type.name}, {self.lexeme!r}, line={self.line}, col={self.column})"
