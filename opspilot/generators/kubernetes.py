"""Kubernetes manifest generator.

Produces one ``Deployment`` and, for every container also declared as a
``service``, one ``Service`` manifest. Manifests are returned as a mapping
of filename -> YAML text so callers (CLI, API) can write each to its own
file, matching how the DSL spec names them (``deployment.yaml`` /
``service.yaml``).
"""

from __future__ import annotations

from opspilot.compiler.ast_nodes import ContainerDecl
from opspilot.compiler.semantic import SymbolTable

_INDENT = "  "


def _sanitize(name: str) -> str:
    """Kubernetes resource names must be lowercase RFC-1123 labels."""

    return name.lower().replace("_", "-")


class KubernetesGenerator:
    """Generates Kubernetes Deployment and Service manifests.

    Usage:
        >>> manifests = KubernetesGenerator(table).generate()
        >>> manifests["api-deployment.yaml"]
    """

    def __init__(self, table: SymbolTable) -> None:
        self.table = table

    def generate(self) -> dict[str, str]:
        """Return ``{filename: yaml_text}`` for every deployed container."""

        manifests: dict[str, str] = {}
        deployed = self.table.deployments or list(self.table.containers.keys())

        for name in deployed:
            container = self.table.containers.get(name)
            if container is None:
                continue
            manifests[f"{_sanitize(name)}-deployment.yaml"] = self._deployment(name, container)
            if name in self.table.services:
                manifests[f"{_sanitize(name)}-service.yaml"] = self._service(name, container)

        return manifests

    def _deployment(self, name: str, container: ContainerDecl) -> str:
        safe = _sanitize(name)
        lines = [
            "apiVersion: apps/v1",
            "kind: Deployment",
            "metadata:",
            f"{_INDENT}name: {safe}",
            f"{_INDENT}labels:",
            f"{_INDENT * 2}app: {safe}",
            f"{_INDENT}annotations:",
            f'{_INDENT * 2}generated-by: "opspilot-x"',
            "spec:",
            f"{_INDENT}replicas: {container.replicas}",
            f"{_INDENT}selector:",
            f"{_INDENT * 2}matchLabels:",
            f"{_INDENT * 3}app: {safe}",
            f"{_INDENT}template:",
            f"{_INDENT * 2}metadata:",
            f"{_INDENT * 3}labels:",
            f"{_INDENT * 4}app: {safe}",
            f"{_INDENT * 2}spec:",
            f"{_INDENT * 3}containers:",
            f"{_INDENT * 4}- name: {safe}",
            f'{_INDENT * 5}image: "{container.image or "scratch"}"',
        ]

        if container.command:
            lines.append(f"{_INDENT * 5}command:")
            lines.append(f'{_INDENT * 6}- "{container.command}"')

        if container.port is not None:
            lines.append(f"{_INDENT * 5}ports:")
            lines.append(f"{_INDENT * 6}- containerPort: {container.port}")

        if container.env:
            lines.append(f"{_INDENT * 5}env:")
            for key, value in container.env.items():
                lines.append(f"{_INDENT * 6}- name: {key}")
                lines.append(f'{_INDENT * 7}value: "{value}"')

        lines.append(f"{_INDENT * 5}resources:")
        lines.append(f"{_INDENT * 6}requests:")
        lines.append(f'{_INDENT * 7}cpu: "100m"')
        lines.append(f'{_INDENT * 7}memory: "128Mi"')
        lines.append(f"{_INDENT * 6}limits:")
        lines.append(f'{_INDENT * 7}cpu: "500m"')
        lines.append(f'{_INDENT * 7}memory: "512Mi"')

        lines.append("")
        return "\n".join(lines)

    def _service(self, name: str, container: ContainerDecl) -> str:
        safe = _sanitize(name)
        port = container.port or 80
        lines = [
            "apiVersion: v1",
            "kind: Service",
            "metadata:",
            f"{_INDENT}name: {safe}",
            f"{_INDENT}labels:",
            f"{_INDENT * 2}app: {safe}",
            "spec:",
            f"{_INDENT}type: ClusterIP",
            f"{_INDENT}selector:",
            f"{_INDENT * 2}app: {safe}",
            f"{_INDENT}ports:",
            f"{_INDENT * 2}- protocol: TCP",
            f"{_INDENT * 3}port: {port}",
            f"{_INDENT * 3}targetPort: {port}",
            "",
        ]
        return "\n".join(lines)
