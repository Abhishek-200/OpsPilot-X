"""Abstract syntax tree node definitions for the OpsPilot DSL.

Every node carries ``line``/``column`` so downstream stages (semantic
analysis, generators) can produce diagnostics that point back at the
original source.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Node:
    """Base class for all AST nodes."""

    line: int
    column: int


@dataclass(slots=True)
class ProjectDecl(Node):
    """``project "Name"`` -- declares the project's display name."""

    name: str


@dataclass(slots=True)
class ServerDecl(Node):
    """``server <name> { os ...; ip ... }``"""

    name: str
    os: str | None = None
    ip: str | None = None


@dataclass(slots=True)
class ContainerDecl(Node):
    """``container <name> { image ...; port ...; replicas ...; ... }``"""

    name: str
    image: str | None = None
    port: int | None = None
    replicas: int = 1
    env: dict[str, str] = field(default_factory=dict)
    command: str | None = None
    depends_on: list[str] = field(default_factory=list)


@dataclass(slots=True)
class NetworkDecl(Node):
    """``network <name>``"""

    name: str


@dataclass(slots=True)
class VolumeDecl(Node):
    """``volume <name>``"""

    name: str


@dataclass(slots=True)
class ServiceDecl(Node):
    """``service <container_name>`` -- exposes a container as a service."""

    target: str


@dataclass(slots=True)
class DeployDecl(Node):
    """``deploy <container_name>`` -- marks a container for deployment."""

    target: str


#: Union of every statement-level AST node.
Statement = (
    ProjectDecl
    | ServerDecl
    | ContainerDecl
    | NetworkDecl
    | VolumeDecl
    | ServiceDecl
    | DeployDecl
)


@dataclass(slots=True)
class Program(Node):
    """Root AST node: an ordered sequence of top-level statements."""

    statements: list[Statement] = field(default_factory=list)

    @property
    def project(self) -> ProjectDecl | None:
        return next((s for s in self.statements if isinstance(s, ProjectDecl)), None)

    @property
    def servers(self) -> list[ServerDecl]:
        return [s for s in self.statements if isinstance(s, ServerDecl)]

    @property
    def containers(self) -> list[ContainerDecl]:
        return [s for s in self.statements if isinstance(s, ContainerDecl)]

    @property
    def networks(self) -> list[NetworkDecl]:
        return [s for s in self.statements if isinstance(s, NetworkDecl)]

    @property
    def volumes(self) -> list[VolumeDecl]:
        return [s for s in self.statements if isinstance(s, VolumeDecl)]

    @property
    def services(self) -> list[ServiceDecl]:
        return [s for s in self.statements if isinstance(s, ServiceDecl)]

    @property
    def deployments(self) -> list[DeployDecl]:
        return [s for s in self.statements if isinstance(s, DeployDecl)]
