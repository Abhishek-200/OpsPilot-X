"""Public keyword registry for the OpsPilot DSL.

Downstream tools (syntax highlighters, editor plugins, documentation
generators) should import from this module rather than reaching into
:mod:`opspilot.compiler.tokens` directly, so the lexer's internals stay
free to evolve independently of external consumers.
"""

from __future__ import annotations

from opspilot.compiler.tokens import KEYWORDS, TokenType

#: All reserved words recognized by the OpsPilot DSL, sorted for stable
#: output in tooling such as syntax highlighters.
RESERVED_WORDS: list[str] = sorted(KEYWORDS.keys())

#: Keywords that introduce a top-level declaration.
DECLARATION_KEYWORDS: frozenset[str] = frozenset(
    {"project", "server", "container", "network", "volume", "service", "deploy"}
)

#: Keywords that only appear as properties inside a block body.
PROPERTY_KEYWORDS: frozenset[str] = frozenset(
    {"os", "ip", "image", "port", "replicas", "env", "command", "depends_on"}
)


def is_keyword(word: str) -> bool:
    """Return True if ``word`` is a reserved OpsPilot DSL keyword."""

    return word in KEYWORDS


def keyword_type(word: str) -> TokenType | None:
    """Return the :class:`TokenType` for a reserved word, or ``None``."""

    return KEYWORDS.get(word)
