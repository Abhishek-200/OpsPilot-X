# Architecture

## Compiler Pipeline

```
 .ops source
      │
      ▼
  ┌────────┐    ┌─────────┐    ┌──────────────┐    ┌───────────────────┐
  │ Lexer  │───▶│ Parser  │───▶│  Semantic    │───▶│   SymbolTable      │
  │        │    │  (AST)  │    │  Analyzer    │    │ (resolved program) │
  └────────┘    └─────────┘    └──────────────┘    └───────────────────┘
                                                              │
                              ┌───────────────────────────────┼───────────────────────────────┐
                              ▼               ▼                ▼               ▼               ▼
                        DockerCompose    Kubernetes       Terraform         Nginx        GitHub Actions
                         Generator       Generator        Generator       Generator       Generator
                              │               │                │               │               │
                              ▼               ▼                ▼               ▼               ▼
                     docker-compose.yml  deployment.yaml   terraform.tf    nginx.conf    deploy.yml
                                          service.yaml
```

Every stage is pure: `Lexer(source).tokenize()` → `Parser(tokens).parse()` →
`SemanticAnalyzer(program).analyze()` → `SymbolTable`. Generators only ever
read a `SymbolTable`; they never touch tokens or the AST, so adding a new
target (say, a Pulumi generator) never requires touching the compiler core.

## System Architecture

```
┌──────────────────────┐        HTTP/JSON        ┌──────────────────────────┐
│   React Frontend      │ ───────────────────────▶│    FastAPI Backend       │
│   (Vite + Monaco)      │◀─────────────────────── │                          │
│                        │                          │  /api/validate           │
│  • DSL editor          │                          │  /api/compile            │
│  • Inline diagnostics  │                          │  /api/generate           │
│  • Output file tabs    │                          │  /api/download (zip)     │
│  • AI panel            │                          │  /api/ai/explain-error   │
└──────────────────────┘                          │  /api/ai/generate-dsl     │
                                                     └────────────┬─────────────┘
                                                                  │ imports directly
                                                                  ▼
                                                     ┌──────────────────────────┐
                                                     │  opspilot (compiler core) │
                                                     │  lexer/parser/semantic/   │
                                                     │  generators                │
                                                     └──────────────┬─────────────┘
                                                                  │ shared by
                                                                  ▼
                                                     ┌──────────────────────────┐
                                                     │   opspilot CLI            │
                                                     │  validate/compile/generate│
                                                     └──────────────────────────┘

                                                     ┌──────────────────────────┐
                                                     │   Groq LLaMA API          │
                                                     │  (error explain, NL→DSL)  │
                                                     └──────────────────────────┘
```

The CLI and the backend both import `opspilot` directly rather than one
wrapping the other — there is exactly one compiler implementation, and both
entry points are thin adapters around it. This is why `backend/app/services/
compiler_service.py` and `opspilot/runtime/cli.py` look structurally
similar: they're solving the same "turn compiler output into a
user-facing result" problem for two different transports (HTTP vs. stdout).

## Why these design choices

* **No regex-based lexing.** Character-by-character scanning keeps line/column
  tracking exact, which both the CLI's caret diagnostics and Monaco's inline
  error markers depend on.
* **Semantic analysis collects all errors, not just the first.** Real
  compilers (rustc, tsc) do this; stopping at the first error means a user
  fixes one problem, recompiles, and immediately hits the next one they
  could have fixed in the same pass.
* **Generators are stateless functions of a `SymbolTable`.** No shared
  mutable state between generators means they can run in any order, in
  parallel, or be unit-tested in complete isolation (see `tests/test_generators.py`).
* **The AI layer never bypasses the compiler.** `generate_dsl_from_description`
  in `ai_service.py` always re-compiles the model's output before returning
  it, so the API's `valid` field is never a guess — it's the same semantic
  analyzer every other code path uses.
* **Zero required runtime deps in the compiler core beyond Rich.** `opspilot/`
  has no FastAPI/pydantic/httpx imports anywhere; the backend depends on the
  compiler, never the other way around, so the CLI stays lightweight and
  the compiler is trivially embeddable elsewhere.
