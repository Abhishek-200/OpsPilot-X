"""Command-line interface for the OpsPilot DSL compiler.

Provides two commands:

    opspilot validate <file.ops>   -- runs lexer/parser/semantic analysis only
    opspilot compile  <file.ops>   -- validates and prints a resolved summary

Both commands render diagnostics with Rich for readable terminal output and
exit with a non-zero status code on failure, making the CLI CI-friendly.
"""

from __future__ import annotations

import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

from opspilot.compiler.errors import OpsPilotError
from opspilot.compiler.lexer import Lexer
from opspilot.compiler.parser import Parser
from opspilot.compiler.semantic import SemanticAnalyzer, SymbolTable
from opspilot.generators.facade import generate_all

console = Console()
error_console = Console(stderr=True, style="bold red")


def compile_source(source: str) -> SymbolTable:
    """Run the full lexer -> parser -> semantic pipeline on ``source``.

    Args:
        source: Raw OpsPilot DSL text.

    Returns:
        The resolved :class:`~opspilot.compiler.semantic.SymbolTable`.

    Raises:
        OpsPilotError: On any lexical, syntax, or semantic error.
    """

    tokens = Lexer(source).tokenize()
    program = Parser(tokens, source).parse()
    return SemanticAnalyzer(program).analyze()


def _read_file(path_str: str) -> str:
    path = Path(path_str)
    if not path.exists():
        error_console.print(f"error: file not found: {path_str}")
        sys.exit(1)
    return path.read_text(encoding="utf-8")


def _render_summary(table: SymbolTable) -> None:
    console.print(f"[bold green]OK[/bold green] project = {table.project_name!r}")

    if table.servers:
        t = Table(title="Servers")
        t.add_column("Name")
        t.add_column("OS")
        t.add_column("IP")
        for name, server in table.servers.items():
            t.add_row(name, str(server.os), str(server.ip))
        console.print(t)

    if table.containers:
        t = Table(title="Containers")
        t.add_column("Name")
        t.add_column("Image")
        t.add_column("Port")
        t.add_column("Replicas")
        t.add_column("Depends On")
        for name, c in table.containers.items():
            t.add_row(name, str(c.image), str(c.port), str(c.replicas), ", ".join(c.depends_on))
        console.print(t)

    if table.networks:
        console.print(f"Networks: {', '.join(table.networks)}")
    if table.volumes:
        console.print(f"Volumes: {', '.join(table.volumes)}")
    if table.services:
        console.print(f"Services: {', '.join(table.services)}")
    if table.deployments:
        console.print(f"Deployments: {', '.join(table.deployments)}")


def cmd_validate(path_str: str) -> int:
    """Validate a DSL file, printing OK or a formatted diagnostic."""

    source = _read_file(path_str)
    try:
        compile_source(source)
    except OpsPilotError as exc:
        error_console.print(exc.format())
        return 1
    console.print(f"[bold green]VALID[/bold green] {path_str}")
    return 0


def cmd_compile(path_str: str) -> int:
    """Compile a DSL file and print a resolved-symbol summary."""

    source = _read_file(path_str)
    try:
        table = compile_source(source)
    except OpsPilotError as exc:
        error_console.print(exc.format())
        return 1
    _render_summary(table)
    return 0


def cmd_generate(path_str: str, out_dir_str: str) -> int:
    """Compile a DSL file and write every infrastructure artifact to disk.

    Writes docker-compose.yml, nginx.conf, terraform.tf, k8s/*.yaml, and
    .github/workflows/deploy.yml under ``out_dir_str``, creating parent
    directories as needed.
    """

    source = _read_file(path_str)
    try:
        table = compile_source(source)
    except OpsPilotError as exc:
        error_console.print(exc.format())
        return 1

    artifacts = generate_all(table)
    out_dir = Path(out_dir_str)
    for relative_path, content in artifacts.items():
        full_path = out_dir / relative_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding="utf-8")
        console.print(f"[bold green]wrote[/bold green] {full_path}")

    console.print(f"\n[bold green]Generated {len(artifacts)} files[/bold green] into {out_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entry point used by both ``python -m opspilot.runtime.cli`` and the
    ``opspilot`` console-script installed via ``pyproject``/``setup.py``.
    """

    args = list(sys.argv[1:] if argv is None else argv)

    if len(args) < 2 or args[0] not in {"validate", "compile", "generate"}:
        console.print(
            "[bold]Usage:[/bold] opspilot [validate|compile] <file.ops>\n"
            "       opspilot generate <file.ops> [output_dir]"
        )
        return 1

    command, path_str = args[0], args[1]
    if command == "validate":
        return cmd_validate(path_str)
    if command == "generate":
        out_dir = args[2] if len(args) > 2 else "./generated"
        return cmd_generate(path_str, out_dir)
    return cmd_compile(path_str)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
