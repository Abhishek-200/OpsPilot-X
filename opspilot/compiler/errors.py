"""Diagnostic exception hierarchy for the OpsPilot DSL compiler.

Every error raised anywhere in the compiler pipeline (lexer, parser,
semantic analyzer) derives from :class:`OpsPilotError` and carries the
source line/column so the CLI and web API can render precise,
human-readable diagnostics -- and so the AI error-explanation feature
(Module 5) has structured data to work with instead of parsing strings.
"""

from __future__ import annotations


class OpsPilotError(Exception):
    """Base class for all OpsPilot DSL compiler diagnostics.

    Attributes:
        message: Human-readable description of the problem.
        line: 1-indexed source line the error occurred on, if known.
        column: 1-indexed source column the error occurred on, if known.
        source_line: The raw text of the offending source line, if available,
            used to render a caret-pointer snippet in CLI output.
    """

    def __init__(
        self,
        message: str,
        line: int | None = None,
        column: int | None = None,
        source_line: str | None = None,
    ) -> None:
        self.message = message
        self.line = line
        self.column = column
        self.source_line = source_line
        super().__init__(self.format())

    def format(self) -> str:
        """Render a compiler-style diagnostic string.

        Example:
            error: unexpected character '$'
              --> line 4, column 9
                4 | container api $ {
                            ^
        """

        header = f"error: {self.message}"
        if self.line is None:
            return header

        location = f"  --> line {self.line}" + (
            f", column {self.column}" if self.column is not None else ""
        )
        parts = [header, location]

        if self.source_line is not None and self.column is not None:
            gutter = f"    {self.line} | "
            parts.append(gutter + self.source_line)
            caret_pad = " " * (len(gutter) + max(self.column - 1, 0))
            parts.append(caret_pad + "^")

        return "\n".join(parts)

    def to_dict(self) -> dict[str, object]:
        """Serialize this diagnostic for JSON API responses."""

        return {
            "type": type(self).__name__,
            "message": self.message,
            "line": self.line,
            "column": self.column,
            "source_line": self.source_line,
            "formatted": self.format(),
        }


class LexerError(OpsPilotError):
    """Raised when the lexer encounters invalid or malformed source text."""


class ParserError(OpsPilotError):
    """Raised when the token stream does not conform to the DSL grammar."""


class SemanticError(OpsPilotError):
    """Raised when a syntactically valid program is semantically invalid.

    Examples include duplicate declarations, references to undeclared
    resources, or property values outside their valid domain (e.g. a
    negative replica count).
    """
