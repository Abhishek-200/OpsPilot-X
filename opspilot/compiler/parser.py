"""Recursive-descent parser for the OpsPilot DSL.

Grammar (EBNF):

    program        := statement* EOF
    statement      := project_decl | server_decl | container_decl
                     | network_decl | volume_decl | service_decl | deploy_decl

    project_decl   := "project" STRING
    server_decl    := "server" IDENT "{" server_prop* "}"
    server_prop    := "os" IDENT | "ip" STRING
    container_decl := "container" IDENT "{" container_prop* "}"
    container_prop := "image" STRING
                     | "port" NUMBER
                     | "replicas" NUMBER
                     | "command" STRING
                     | "env" IDENT COLON STRING
                     | "depends_on" "[" IDENT ("," IDENT)* "]"
    network_decl   := "network" IDENT
    volume_decl    := "volume" IDENT
    service_decl   := "service" IDENT
    deploy_decl    := "deploy" IDENT
"""

from __future__ import annotations

from opspilot.compiler.ast_nodes import (
    ContainerDecl,
    DeployDecl,
    NetworkDecl,
    Node,
    Program,
    ProjectDecl,
    ServerDecl,
    ServiceDecl,
    Statement,
    VolumeDecl,
)
from opspilot.compiler.errors import ParserError
from opspilot.compiler.tokens import Token, TokenType


class Parser:
    """Consumes a token stream and produces a :class:`Program` AST.

    Usage:
        >>> from opspilot.compiler.lexer import Lexer
        >>> tokens = Lexer('project "Demo"').tokenize()
        >>> program = Parser(tokens, 'project "Demo"').parse()
    """

    def __init__(self, tokens: list[Token], source: str = "") -> None:
        self.tokens = tokens
        self._source_lines = source.splitlines() or [""]
        self.pos = 0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def parse(self) -> Program:
        first = self._peek()
        program = Program(line=first.line, column=first.column, statements=[])
        while not self._check(TokenType.EOF):
            program.statements.append(self._statement())
        return program

    # ------------------------------------------------------------------
    # Statement dispatch
    # ------------------------------------------------------------------
    def _statement(self) -> Statement:
        token = self._peek()
        dispatch = {
            TokenType.PROJECT: self._project_decl,
            TokenType.SERVER: self._server_decl,
            TokenType.CONTAINER: self._container_decl,
            TokenType.NETWORK: self._network_decl,
            TokenType.VOLUME: self._volume_decl,
            TokenType.SERVICE: self._service_decl,
            TokenType.DEPLOY: self._deploy_decl,
        }
        handler = dispatch.get(token.type)
        if handler is None:
            raise self._error(
                f"expected a declaration (project, server, container, network, "
                f"volume, service, deploy) but found {token.lexeme!r}",
                token,
            )
        return handler()

    def _project_decl(self) -> ProjectDecl:
        start = self._consume(TokenType.PROJECT)
        name_token = self._consume(TokenType.STRING, "expected project name string")
        return ProjectDecl(line=start.line, column=start.column, name=name_token.literal)

    def _server_decl(self) -> ServerDecl:
        start = self._consume(TokenType.SERVER)
        name_token = self._consume(TokenType.IDENT, "expected server name")
        node = ServerDecl(line=start.line, column=start.column, name=name_token.lexeme)
        self._consume(TokenType.LBRACE, "expected '{' to open server block")
        while not self._check(TokenType.RBRACE):
            prop_token = self._peek()
            if self._match(TokenType.OS):
                node.os = self._consume(TokenType.IDENT, "expected OS identifier").lexeme
            elif self._match(TokenType.IP):
                node.ip = self._consume(TokenType.STRING, "expected IP address string").literal
            else:
                raise self._error(
                    f"unknown server property {prop_token.lexeme!r} "
                    "(expected 'os' or 'ip')",
                    prop_token,
                )
        self._consume(TokenType.RBRACE, "expected '}' to close server block")
        return node

    def _container_decl(self) -> ContainerDecl:
        start = self._consume(TokenType.CONTAINER)
        name_token = self._consume(TokenType.IDENT, "expected container name")
        node = ContainerDecl(line=start.line, column=start.column, name=name_token.lexeme)
        self._consume(TokenType.LBRACE, "expected '{' to open container block")
        while not self._check(TokenType.RBRACE):
            prop_token = self._peek()
            if self._match(TokenType.IMAGE):
                node.image = self._consume(TokenType.STRING, "expected image string").literal
            elif self._match(TokenType.PORT):
                node.port = self._consume(TokenType.NUMBER, "expected port number").literal
            elif self._match(TokenType.REPLICAS):
                node.replicas = self._consume(
                    TokenType.NUMBER, "expected replicas number"
                ).literal
            elif self._match(TokenType.COMMAND):
                node.command = self._consume(TokenType.STRING, "expected command string").literal
            elif self._match(TokenType.ENV):
                key_token = self._consume(TokenType.IDENT, "expected environment variable name")
                self._consume(TokenType.COLON, "expected ':' after env variable name")
                value_token = self._consume(TokenType.STRING, "expected environment value string")
                node.env[key_token.lexeme] = value_token.literal
            elif self._match(TokenType.DEPENDS_ON):
                node.depends_on = self._ident_list()
            else:
                raise self._error(
                    f"unknown container property {prop_token.lexeme!r} "
                    "(expected image, port, replicas, command, env, or depends_on)",
                    prop_token,
                )
        self._consume(TokenType.RBRACE, "expected '}' to close container block")
        return node

    def _network_decl(self) -> NetworkDecl:
        start = self._consume(TokenType.NETWORK)
        name_token = self._consume(TokenType.IDENT, "expected network name")
        return NetworkDecl(line=start.line, column=start.column, name=name_token.lexeme)

    def _volume_decl(self) -> VolumeDecl:
        start = self._consume(TokenType.VOLUME)
        name_token = self._consume(TokenType.IDENT, "expected volume name")
        return VolumeDecl(line=start.line, column=start.column, name=name_token.lexeme)

    def _service_decl(self) -> ServiceDecl:
        start = self._consume(TokenType.SERVICE)
        target_token = self._consume(TokenType.IDENT, "expected container name after 'service'")
        return ServiceDecl(line=start.line, column=start.column, target=target_token.lexeme)

    def _deploy_decl(self) -> DeployDecl:
        start = self._consume(TokenType.DEPLOY)
        target_token = self._consume(TokenType.IDENT, "expected container name after 'deploy'")
        return DeployDecl(line=start.line, column=start.column, target=target_token.lexeme)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _ident_list(self) -> list[str]:
        self._consume(TokenType.LBRACKET, "expected '[' to start list")
        items: list[str] = []
        if not self._check(TokenType.RBRACKET):
            items.append(self._consume(TokenType.IDENT, "expected identifier").lexeme)
            while self._match(TokenType.COMMA):
                items.append(self._consume(TokenType.IDENT, "expected identifier").lexeme)
        self._consume(TokenType.RBRACKET, "expected ']' to close list")
        return items

    def _peek(self) -> Token:
        return self.tokens[self.pos]

    def _previous(self) -> Token:
        return self.tokens[self.pos - 1]

    def _check(self, token_type: TokenType) -> bool:
        return self._peek().type == token_type

    def _match(self, *types: TokenType) -> bool:
        if self._peek().type in types:
            self.pos += 1
            return True
        return False

    def _consume(self, token_type: TokenType, message: str = "") -> Token:
        if self._check(token_type):
            token = self._peek()
            self.pos += 1
            return token
        found = self._peek()
        expected = message or f"expected {token_type.name}"
        raise self._error(f"{expected}, but found {found.lexeme!r}", found)

    def _error(self, message: str, token: Token) -> ParserError:
        source_line = ""
        if 1 <= token.line <= len(self._source_lines):
            source_line = self._source_lines[token.line - 1]
        return ParserError(message, token.line, token.column, source_line)


def _node_repr(node: Node) -> str:  # pragma: no cover - debugging aid
    return f"{type(node).__name__}(line={node.line}, col={node.column})"
