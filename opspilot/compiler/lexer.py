"""Lexer for the OpsPilot DSL.

Converts raw source text into a flat list of :class:`~opspilot.compiler.tokens.Token`
objects. The lexer is hand-written (no regex-based tokenizing) so that
column/line tracking is exact and error recovery messages can point at the
precise offending character.
"""

from __future__ import annotations

from opspilot.compiler.errors import LexerError
from opspilot.compiler.tokens import KEYWORDS, Token, TokenType

_SINGLE_CHAR_TOKENS: dict[str, TokenType] = {
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
    "[": TokenType.LBRACKET,
    "]": TokenType.RBRACKET,
    ",": TokenType.COMMA,
    ":": TokenType.COLON,
}


class Lexer:
    """Tokenizes OpsPilot DSL source code.

    Usage:
        >>> lexer = Lexer('project "Demo"')
        >>> tokens = lexer.tokenize()
    """

    def __init__(self, source: str) -> None:
        self.source = source
        self._lines = source.splitlines() or [""]
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens: list[Token] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def tokenize(self) -> list[Token]:
        """Scan the full source and return the list of tokens, EOF-terminated."""

        while not self._at_end():
            self._skip_whitespace_and_comments()
            if self._at_end():
                break
            start_line, start_col = self.line, self.column
            char = self._advance()

            if char == "\n":
                # Newlines are already consumed by _skip_whitespace_and_comments
                # in most cases; this branch guards direct falls-through.
                continue
            elif char == '"':
                self._string(start_line, start_col)
            elif char.isdigit():
                self._number(char, start_line, start_col)
            elif char.isalpha() or char == "_":
                self._identifier_or_keyword(char, start_line, start_col)
            elif char in _SINGLE_CHAR_TOKENS:
                self.tokens.append(
                    Token(_SINGLE_CHAR_TOKENS[char], char, None, start_line, start_col)
                )
            else:
                raise LexerError(
                    f"unexpected character {char!r}",
                    start_line,
                    start_col,
                    self._source_line(start_line),
                )

        self.tokens.append(Token(TokenType.EOF, "", None, self.line, self.column))
        return self.tokens

    # ------------------------------------------------------------------
    # Character scanning helpers
    # ------------------------------------------------------------------
    def _at_end(self) -> bool:
        return self.pos >= len(self.source)

    def _peek(self, offset: int = 0) -> str:
        idx = self.pos + offset
        if idx >= len(self.source):
            return "\0"
        return self.source[idx]

    def _advance(self) -> str:
        char = self.source[self.pos]
        self.pos += 1
        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char

    def _source_line(self, line_number: int) -> str:
        if 1 <= line_number <= len(self._lines):
            return self._lines[line_number - 1]
        return ""

    def _skip_whitespace_and_comments(self) -> None:
        while not self._at_end():
            char = self._peek()
            if char in " \t\r\n":
                self._advance()
            elif char == "#":
                while not self._at_end() and self._peek() != "\n":
                    self._advance()
            else:
                break

    # ------------------------------------------------------------------
    # Token producers
    # ------------------------------------------------------------------
    def _string(self, start_line: int, start_col: int) -> None:
        chars: list[str] = []
        while not self._at_end() and self._peek() != '"':
            if self._peek() == "\n":
                raise LexerError(
                    "unterminated string literal",
                    start_line,
                    start_col,
                    self._source_line(start_line),
                )
            chars.append(self._advance())

        if self._at_end():
            raise LexerError(
                "unterminated string literal",
                start_line,
                start_col,
                self._source_line(start_line),
            )

        self._advance()  # consume closing quote
        value = "".join(chars)
        self.tokens.append(
            Token(TokenType.STRING, f'"{value}"', value, start_line, start_col)
        )

    def _number(self, first_digit: str, start_line: int, start_col: int) -> None:
        digits = [first_digit]
        is_float = False
        while self._peek().isdigit():
            digits.append(self._advance())
        if self._peek() == "." and self._peek(1).isdigit():
            is_float = True
            digits.append(self._advance())
            while self._peek().isdigit():
                digits.append(self._advance())

        lexeme = "".join(digits)
        literal: int | float = float(lexeme) if is_float else int(lexeme)
        self.tokens.append(Token(TokenType.NUMBER, lexeme, literal, start_line, start_col))

    def _identifier_or_keyword(self, first_char: str, start_line: int, start_col: int) -> None:
        chars = [first_char]
        while self._peek().isalnum() or self._peek() in "_-":
            chars.append(self._advance())

        lexeme = "".join(chars)
        token_type = KEYWORDS.get(lexeme, TokenType.IDENT)
        literal = lexeme if token_type == TokenType.IDENT else None
        self.tokens.append(Token(token_type, lexeme, literal, start_line, start_col))
