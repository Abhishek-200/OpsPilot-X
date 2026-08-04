# OpsPilot X

**An AI-powered DevOps Domain Specific Language (DSL) and compiler.**

OpsPilot X lets you describe infrastructure — servers, containers, networks,
volumes, services, and deployments — in a small declarative language, then
compiles that description into real infrastructure artifacts (Docker Compose,
Kubernetes manifests, Terraform, Nginx config, CI pipelines). This repository
currently contains **Module 1: the Compiler Core**.

## Status

| Module | Contents | Status |
|---|---|---|
| 1 | Compiler core (lexer, parser, AST, semantic analyzer, CLI, tests) | ✅ Complete |
| 2 | Infrastructure generators (Compose/K8s/Terraform/Nginx/CI) | ✅ Complete |
| 3 | Backend API (FastAPI) | ✅ Complete |
| 4 | Frontend (React + Monaco) | ✅ Complete |
| 5 | AI features (error explanation, DSL generation) | ✅ Complete (in backend) |
| 6 | Deployment (Docker Compose, CI, architecture docs) | ✅ Complete |

> **Verification note.** Modules 1–2 (the Python compiler core) were
> actually executed in the build sandbox: all 41 tests pass, and both
> example `.ops` files were compiled end-to-end with real output inspected.
> Modules 3–6 (FastAPI backend, React frontend, Docker/CI) are complete,
> internally consistent, and syntax-verified, but the build sandbox had no
> network access to `pip install fastapi/pydantic` or `npm install`, so
> they have not been runtime-executed here. Run `pip install -e ".[dev]"`
> at the repo root, then see [Quickstart](#quickstart) below to verify them
> yourself — that's expected to work without modification, but treat it as
> unverified until you've run it once.

## The Language

```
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
```

### Grammar

```
program        := statement* EOF
statement      := project_decl | server_decl | container_decl
                 | network_decl | volume_decl | service_decl | deploy_decl

project_decl   := "project" STRING
server_decl    := "server" IDENT "{" server_prop* "}"
server_prop    := "os" IDENT | "ip" STRING
container_decl := "container" IDENT "{" container_prop* "}"
container_prop := "image" STRING | "port" NUMBER | "replicas" NUMBER
                 | "command" STRING | "env" IDENT ":" STRING
                 | "depends_on" "[" IDENT ("," IDENT)* "]"
network_decl   := "network" IDENT
volume_decl    := "volume" IDENT
service_decl   := "service" IDENT
deploy_decl    := "deploy" IDENT
```

## Compiler Pipeline

```
Source (.ops) → Lexer → Parser → AST → Semantic Analyzer → SymbolTable
```

* **Lexer** (`opspilot/compiler/lexer.py`) — hand-written scanner with exact
  line/column tracking, comment stripping (`# ...`), string and numeric
  literals.
* **Parser** (`opspilot/compiler/parser.py`) — recursive-descent parser
  producing an AST of typed dataclass nodes (`opspilot/compiler/ast_nodes.py`).
* **Semantic Analyzer** (`opspilot/compiler/semantic.py`) — resolves symbols,
  rejects duplicate declarations, validates port ranges and replica counts,
  and checks that `service`/`deploy`/`depends_on` all reference containers
  that actually exist. Collects *every* error in one pass rather than
  failing fast, so tooling can surface a complete diagnostic report.
* **Errors** (`opspilot/compiler/errors.py`) — a small exception hierarchy
  (`LexerError`, `ParserError`, `SemanticError`) that renders Rust-style
  diagnostics with a source snippet and caret, and serializes to JSON for
  the future FastAPI backend.

## Installation

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## CLI Usage

```bash
# Validate a file (exit code 0 = valid, 1 = errors)
opspilot validate examples/production.ops

# Compile and print a resolved summary table
opspilot compile examples/production.ops

# See the diagnostic renderer in action
opspilot compile examples/invalid.ops
```

Example failure output:

```
error: container 'api' has invalid port 99999 (must be 1-65535)
  --> line 5, column 3
    5 |   port 99999
        ^
```

### Generating infrastructure (Module 2)

```bash
opspilot generate examples/production.ops ./generated
```

Writes a complete, ready-to-use infrastructure bundle:

```
generated/
├── docker-compose.yml
├── nginx.conf
├── terraform.tf
├── k8s/
│   ├── api-deployment.yaml
│   └── api-service.yaml
└── .github/
    └── workflows/
        └── deploy.yml
```

* **Docker Compose** — one service per `container`, wired to declared
  `network`s and `volume`s, `depends_on` preserved, `replicas > 1` becomes
  a `deploy.replicas` block.
* **Kubernetes** — a `Deployment` for every container reachable from a
  `deploy` statement, plus a `Service` for any of those also exposed via
  `service`. Sane default resource requests/limits are always included.
* **Terraform (AWS)** — one `aws_instance` per `server` block (OS →
  AMI mapping for Ubuntu/Debian/Amazon Linux), with a generated
  `aws_security_group` opening exactly the ports used by deployed
  containers, and a `public_ip` output per instance.
* **Nginx** — a reverse-proxy `server` block per `service`, upstream-named
  to match the Compose service name so it resolves correctly on the same
  Docker network.
* **GitHub Actions** — a two-job workflow (`build-and-push` → `deploy`)
  using real, versioned actions (`docker/build-push-action@v5`,
  `appleboy/ssh-action@v1.0.3`) against `secrets.DEPLOY_HOST` /
  `DEPLOY_USER` / `DEPLOY_SSH_KEY`, ready to run once those secrets exist.

Generators live in `opspilot/generators/` and each takes the same
`SymbolTable` produced by the semantic analyzer — no re-parsing, no
duplicated validation logic. `opspilot/generators/facade.py` runs all five
and returns a flat `{filename: contents}` map, which is what both the CLI
and the future FastAPI backend (Module 3) consume.

## Running Tests

```bash
pytest -v --cov=opspilot
```

41 tests cover the lexer, parser, semantic analyzer, and every generator,
including every error path (unterminated strings, unexpected characters,
missing braces, duplicate declarations, undeclared references,
self-dependencies, out-of-range values) and structural assertions on every
generated artifact.

## Project Layout

```
OpsPilot-X/
├── opspilot/
│   ├── compiler/
│   │   ├── tokens.py       # TokenType enum + Token dataclass
│   │   ├── keywords.py     # Public keyword registry
│   │   ├── lexer.py        # Source -> tokens
│   │   ├── ast_nodes.py    # AST dataclasses
│   │   ├── parser.py       # Tokens -> AST
│   │   ├── semantic.py     # AST -> SymbolTable (+ validation)
│   │   └── errors.py       # LexerError / ParserError / SemanticError
│   ├── runtime/
│   │   └── cli.py          # `opspilot validate|compile|generate` commands
│   └── generators/
│       ├── docker_compose.py
│       ├── kubernetes.py
│       ├── terraform.py
│       ├── nginx.py
│       ├── github_actions.py
│       └── facade.py       # generate_all(table) -> {filename: contents}
├── examples/
│   ├── production.ops
│   └── invalid.ops
├── tests/
│   ├── test_lexer.py
│   ├── test_parser.py
│   ├── test_semantic.py
│   └── test_generators.py
├── pyproject.toml
├── requirements.txt
├── LICENSE
└── README.md
```

## Design Notes

* **No regex tokenizing** — the lexer walks characters directly so
  line/column positions are always exact, which matters for both CLI
  diagnostics and the planned AI error-explainer (Module 5).
* **Fail-soft semantic analysis** — the analyzer accumulates all errors
  instead of stopping at the first, matching how real compilers (rustc,
  tsc) report multiple problems per run.
* **Typed AST via dataclasses** — every node is a `slots=True` dataclass,
  keeping memory low and giving static type checkers full visibility.
* **Diagnostics as data** — `OpsPilotError.to_dict()` exists specifically so
  Module 3's FastAPI backend can return structured JSON errors to the
  Module 4 React/Monaco frontend instead of parsing exception strings.

## Quickstart (full stack)

```bash
git clone <this-repo> && cd OpsPilot-X
cp .env.example .env        # optional: add GROQ_API_KEY for AI features
docker compose up --build
```

* Frontend: http://localhost:5173
* Backend docs (Swagger UI): http://localhost:8000/docs

Or run each piece locally without Docker:

```bash
# 1. Compiler + CLI
pip install -e ".[dev]"
pytest -v

# 2. Backend
pip install -r backend/requirements.txt
cd backend && uvicorn app.main:app --reload --port 8000

# 3. Frontend (separate terminal)
cd frontend && npm install && npm run dev
```

## What AI Actually Does Here

Two real, non-mocked integrations against Groq's LLaMA 3.3 70B, both of
which round-trip through the *real compiler* rather than trusting the
model's output blindly:

* **Explain compiler errors** (`POST /api/ai/explain-error`) — sends the
  source and a diagnostic message, gets back a plain-English explanation
  plus a suggested DSL fix. Surfaced in the frontend via the "explain"
  button next to every error.
* **Generate DSL from English** (`POST /api/ai/generate-dsl`) — sends a
  plain-English infrastructure description, gets back OpsPilot DSL source.
  That source is immediately re-compiled server-side before being returned,
  so the response's `valid` field reflects the real semantic analyzer, not
  the model's self-assessment.

Both require `GROQ_API_KEY` to be set; without it, the endpoints return a
clear `503` rather than failing silently or fabricating a response.

## Full Project Layout

```
OpsPilot-X/
├── opspilot/                  # Module 1 + 2: compiler core + generators
│   ├── compiler/
│   └── generators/
├── backend/                   # Module 3 + 5: FastAPI + AI routes
│   ├── app/
│   │   ├── api/               # compiler_routes.py, ai_routes.py
│   │   ├── models/schemas.py  # Pydantic request/response contracts
│   │   ├── services/          # compiler_service.py, ai_service.py
│   │   └── main.py
│   ├── tests/test_api.py
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                  # Module 4: React + TS + Tailwind + Monaco
│   ├── src/
│   │   ├── components/        # DslEditor, OutputPanel, DiagnosticsPanel,
│   │   │                       # SummaryPanel, AiPanel
│   │   ├── lib/api.ts          # typed backend client
│   │   └── App.tsx
│   ├── Dockerfile
│   └── nginx.container.conf
├── examples/
├── tests/                     # opspilot compiler test suite
├── docs/ARCHITECTURE.md       # Module 6: pipeline + system diagrams
├── .github/workflows/ci.yml   # Module 6: repo CI (test/build/docker)
├── docker-compose.yml         # Module 6: full-stack local deployment
├── .env.example
├── pyproject.toml
└── README.md
```

## Honest Status

This project was built and documented in full across all six planned
modules. The Python compiler core (lexer → parser → semantic analyzer →
five generators) was executed and tested in the build environment: 41
tests passing, both a valid and a deliberately-broken example program
compiled end-to-end with real inspected output. The FastAPI backend and
React frontend are complete and internally consistent but were written in
a sandboxed environment without package-registry access, so they have not
themselves been executed — run the Quickstart above to verify them, and
please open an issue if anything doesn't build cleanly on the first try.
