"""Semantic analysis for the OpsPilot DSL.

Walks a syntactically valid :class:`~opspilot.compiler.ast_nodes.Program`
and enforces the rules that the grammar alone cannot express:

* No duplicate names within a single declaration kind.
* ``service`` and ``deploy`` targets must reference a declared container.
* ``depends_on`` targets must reference a declared container and must not
  create a self-dependency.
* ``container.port`` must be in the valid TCP/UDP range (1-65535).
* ``container.replicas`` must be a positive integer.
* Exactly zero or one ``project`` declaration is allowed.

Emits every diagnostic it finds (rather than stopping at the first) so a
single compile pass gives the user (or the AI error-explainer) a complete
picture.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from opspilot.compiler.ast_nodes import ContainerDecl, Program
from opspilot.compiler.errors import SemanticError

_MIN_PORT = 1
_MAX_PORT = 65535


@dataclass(slots=True)
class SymbolTable:
    """Resolved symbols produced by a successful semantic analysis pass."""

    project_name: str | None = None
    servers: dict[str, object] = field(default_factory=dict)
    containers: dict[str, ContainerDecl] = field(default_factory=dict)
    networks: dict[str, object] = field(default_factory=dict)
    volumes: dict[str, object] = field(default_factory=dict)
    services: list[str] = field(default_factory=list)
    deployments: list[str] = field(default_factory=list)


class SemanticAnalyzer:
    """Validates a :class:`Program` AST and builds its :class:`SymbolTable`.

    Usage:
        >>> analyzer = SemanticAnalyzer(program)
        >>> symbols = analyzer.analyze()  # raises SemanticError list on failure
    """

    def __init__(self, program: Program) -> None:
        self.program = program
        self.errors: list[SemanticError] = []

    def analyze(self) -> SymbolTable:
        """Run all checks and return the resolved symbol table.

        Raises:
            SemanticError: If one or more semantic violations are found.
                The raised error's ``message`` summarizes the count; the
                full list is available via the ``errors`` attribute of the
                analyzer instance for callers that want every diagnostic.
        """

        table = SymbolTable()
        self._check_project(table)
        self._check_servers(table)
        self._check_containers(table)
        self._check_networks(table)
        self._check_volumes(table)
        self._check_services(table)
        self._check_deployments(table)
        self._check_depends_on(table)

        if self.errors:
            if len(self.errors) == 1:
                raise self.errors[0]
            summary = "; ".join(e.message for e in self.errors)
            raise SemanticError(f"{len(self.errors)} semantic errors found: {summary}")

        return table

    # ------------------------------------------------------------------
    # Individual checks
    # ------------------------------------------------------------------
    def _check_project(self, table: SymbolTable) -> None:
        projects = self.program.project
        all_projects = [s for s in self.program.statements if type(s).__name__ == "ProjectDecl"]
        if len(all_projects) > 1:
            extra = all_projects[1]
            self.errors.append(
                SemanticError("duplicate 'project' declaration", extra.line, extra.column)
            )
        if projects is not None:
            table.project_name = projects.name

    def _check_servers(self, table: SymbolTable) -> None:
        for server in self.program.servers:
            if server.name in table.servers:
                self.errors.append(
                    SemanticError(
                        f"duplicate server declaration {server.name!r}",
                        server.line,
                        server.column,
                    )
                )
                continue
            table.servers[server.name] = server

    def _check_containers(self, table: SymbolTable) -> None:
        for container in self.program.containers:
            if container.name in table.containers:
                self.errors.append(
                    SemanticError(
                        f"duplicate container declaration {container.name!r}",
                        container.line,
                        container.column,
                    )
                )
                continue

            if container.image is None:
                self.errors.append(
                    SemanticError(
                        f"container {container.name!r} is missing required 'image' property",
                        container.line,
                        container.column,
                    )
                )

            if container.port is not None and not (
                _MIN_PORT <= container.port <= _MAX_PORT
            ):
                self.errors.append(
                    SemanticError(
                        f"container {container.name!r} has invalid port "
                        f"{container.port} (must be {_MIN_PORT}-{_MAX_PORT})",
                        container.line,
                        container.column,
                    )
                )

            if container.replicas < 1:
                self.errors.append(
                    SemanticError(
                        f"container {container.name!r} must have replicas >= 1, "
                        f"got {container.replicas}",
                        container.line,
                        container.column,
                    )
                )

            table.containers[container.name] = container

    def _check_networks(self, table: SymbolTable) -> None:
        for network in self.program.networks:
            if network.name in table.networks:
                self.errors.append(
                    SemanticError(
                        f"duplicate network declaration {network.name!r}",
                        network.line,
                        network.column,
                    )
                )
                continue
            table.networks[network.name] = network

    def _check_volumes(self, table: SymbolTable) -> None:
        for volume in self.program.volumes:
            if volume.name in table.volumes:
                self.errors.append(
                    SemanticError(
                        f"duplicate volume declaration {volume.name!r}",
                        volume.line,
                        volume.column,
                    )
                )
                continue
            table.volumes[volume.name] = volume

    def _check_services(self, table: SymbolTable) -> None:
        for service in self.program.services:
            if service.target not in table.containers:
                self.errors.append(
                    SemanticError(
                        f"service references undeclared container {service.target!r}",
                        service.line,
                        service.column,
                    )
                )
                continue
            table.services.append(service.target)

    def _check_deployments(self, table: SymbolTable) -> None:
        for deploy in self.program.deployments:
            if deploy.target not in table.containers:
                self.errors.append(
                    SemanticError(
                        f"deploy references undeclared container {deploy.target!r}",
                        deploy.line,
                        deploy.column,
                    )
                )
                continue
            table.deployments.append(deploy.target)

    def _check_depends_on(self, table: SymbolTable) -> None:
        for container in self.program.containers:
            for dep in container.depends_on:
                if dep == container.name:
                    self.errors.append(
                        SemanticError(
                            f"container {container.name!r} cannot depend on itself",
                            container.line,
                            container.column,
                        )
                    )
                elif dep not in table.containers:
                    self.errors.append(
                        SemanticError(
                            f"container {container.name!r} depends_on undeclared "
                            f"container {dep!r}",
                            container.line,
                            container.column,
                        )
                    )
