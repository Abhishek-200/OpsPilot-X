"""Generator orchestration facade.

Ties together every individual generator (Docker Compose, Kubernetes,
Terraform, Nginx, GitHub Actions) so callers -- the CLI, and later the
FastAPI backend -- can request "all infrastructure artifacts for this
program" in a single call instead of wiring up five generators by hand.
"""

from __future__ import annotations

from opspilot.compiler.semantic import SymbolTable
from opspilot.generators.docker_compose import DockerComposeGenerator
from opspilot.generators.github_actions import GitHubActionsGenerator
from opspilot.generators.kubernetes import KubernetesGenerator
from opspilot.generators.nginx import NginxGenerator
from opspilot.generators.terraform import TerraformGenerator


def generate_all(table: SymbolTable) -> dict[str, str]:
    """Run every generator and return ``{relative_filename: file_contents}``.

    Args:
        table: The resolved symbol table produced by
            :class:`~opspilot.compiler.semantic.SemanticAnalyzer`.

    Returns:
        A flat mapping suitable for writing straight to disk or zipping
        into a downloadable bundle (see ``opspilot.runtime.cli``).
    """

    artifacts: dict[str, str] = {
        "docker-compose.yml": DockerComposeGenerator(table).generate(),
        "nginx.conf": NginxGenerator(table).generate(),
        "terraform.tf": TerraformGenerator(table).generate(),
    }

    for filename, content in KubernetesGenerator(table).generate().items():
        artifacts[f"k8s/{filename}"] = content

    workflow = GitHubActionsGenerator(table).generate()
    artifacts[".github/workflows/deploy.yml"] = workflow

    return artifacts
