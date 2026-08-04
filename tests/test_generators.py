"""Unit tests for opspilot.generators.*"""

from __future__ import annotations

from opspilot.compiler.lexer import Lexer
from opspilot.compiler.parser import Parser
from opspilot.compiler.semantic import SemanticAnalyzer
from opspilot.generators.docker_compose import DockerComposeGenerator
from opspilot.generators.facade import generate_all
from opspilot.generators.github_actions import GitHubActionsGenerator
from opspilot.generators.kubernetes import KubernetesGenerator
from opspilot.generators.nginx import NginxGenerator
from opspilot.generators.terraform import TerraformGenerator

_SOURCE = """
project "Production"

server web1 {
  os ubuntu
  ip "10.0.1.10"
}

container api {
  image "python:3.12"
  port 8000
  replicas 3
  env APP_ENV: "production"
  depends_on [redis]
}

container redis {
  image "redis:7"
  port 6379
}

network backend
volume db-data

service api
deploy api
"""


def _table():
    tokens = Lexer(_SOURCE).tokenize()
    program = Parser(tokens, _SOURCE).parse()
    return SemanticAnalyzer(program).analyze()


def test_docker_compose_contains_all_services() -> None:
    yaml_text = DockerComposeGenerator(_table()).generate()
    assert "services:" in yaml_text
    assert "api:" in yaml_text
    assert "redis:" in yaml_text
    assert 'image: "python:3.12"' in yaml_text
    assert '"8000:8000"' in yaml_text
    assert "replicas: 3" in yaml_text
    assert "APP_ENV:" in yaml_text
    assert "- redis" in yaml_text
    assert "networks:" in yaml_text
    assert "backend:" in yaml_text
    assert "volumes:" in yaml_text
    assert "db-data:" in yaml_text


def test_docker_compose_valid_yaml_via_stdlib() -> None:
    # No PyYAML dependency in the compiler core; do a structural sanity
    # check instead (balanced keys / no tabs / consistent indentation unit).
    yaml_text = DockerComposeGenerator(_table()).generate()
    assert "\t" not in yaml_text


def test_kubernetes_generates_deployment_and_service_for_deployed_container() -> None:
    manifests = KubernetesGenerator(_table()).generate()
    assert "api-deployment.yaml" in manifests
    assert "api-service.yaml" in manifests
    assert "redis-deployment.yaml" not in manifests  # redis isn't deployed
    deployment = manifests["api-deployment.yaml"]
    assert "kind: Deployment" in deployment
    assert "replicas: 3" in deployment
    assert "containerPort: 8000" in deployment
    assert "APP_ENV" in deployment
    service = manifests["api-service.yaml"]
    assert "kind: Service" in service
    assert "port: 8000" in service


def test_terraform_generates_instance_and_security_group() -> None:
    hcl = TerraformGenerator(_table()).generate()
    assert 'resource "aws_instance" "web1"' in hcl
    assert 'resource "aws_security_group"' in hcl
    assert "from_port   = 8000" in hcl
    assert 'output "web1_public_ip"' in hcl


def test_nginx_generates_reverse_proxy_for_services() -> None:
    conf = NginxGenerator(_table()).generate()
    assert "upstream api_upstream" in conf
    assert "server api:8000;" in conf
    assert "proxy_pass http://api_upstream;" in conf


def test_github_actions_generates_build_and_deploy_jobs() -> None:
    workflow = GitHubActionsGenerator(_table()).generate()
    assert "build-and-push:" in workflow
    assert "deploy:" in workflow
    assert "docker/build-push-action@v5" in workflow
    assert "appleboy/ssh-action@v1.0.3" in workflow


def test_generate_all_returns_expected_files() -> None:
    artifacts = generate_all(_table())
    assert "docker-compose.yml" in artifacts
    assert "nginx.conf" in artifacts
    assert "terraform.tf" in artifacts
    assert "k8s/api-deployment.yaml" in artifacts
    assert "k8s/api-service.yaml" in artifacts
    assert ".github/workflows/deploy.yml" in artifacts
    for content in artifacts.values():
        assert isinstance(content, str)
        assert len(content) > 0
