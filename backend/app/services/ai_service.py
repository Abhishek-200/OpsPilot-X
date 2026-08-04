"""AI service layer: compiler-error explanation and English-to-DSL generation.

Uses Groq's OpenAI-compatible chat completions endpoint (the same
provider Abhishek's other projects standardize on) via plain `httpx`
rather than a heavier SDK, keeping the backend's dependency footprint
small. The API key is read from the ``GROQ_API_KEY`` environment
variable; if it is unset, callers get a clear, typed error instead of a
silent no-op or a hallucinated response.
"""

from __future__ import annotations

import os

import httpx

from opspilot.compiler.errors import OpsPilotError
from opspilot.compiler.lexer import Lexer
from opspilot.compiler.parser import Parser
from opspilot.compiler.semantic import SemanticAnalyzer

from app.models.schemas import Diagnostic, ExplainErrorResponse, GenerateDslResponse

_GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
_GROQ_MODEL = "llama-3.3-70b-versatile"

_DSL_REFERENCE = """\
The OpsPilot DSL grammar:

project "Name"

server <name> {
  os <ubuntu|debian|amazonlinux>
  ip "x.x.x.x"
}

container <name> {
  image "repo:tag"
  port <number>
  replicas <number>
  command "shell command"
  env KEY: "value"
  depends_on [other_container, ...]
}

network <name>
volume <name>
service <container_name>
deploy <container_name>
"""


class AIServiceError(RuntimeError):
    """Raised when the AI backend is unreachable or misconfigured."""


def _require_api_key() -> str:
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise AIServiceError(
            "GROQ_API_KEY is not configured on the server. Set it as an "
            "environment variable to enable AI features."
        )
    return api_key


async def _chat_completion(system_prompt: str, user_prompt: str) -> str:
    """Send a single-turn chat completion request to Groq and return the text."""

    api_key = _require_api_key()
    payload = {
        "model": _GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 1024,
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(_GROQ_API_URL, json=payload, headers=headers)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise AIServiceError(
                f"Groq API returned {exc.response.status_code}: {exc.response.text}"
            ) from exc
        except httpx.RequestError as exc:
            raise AIServiceError(f"Failed to reach Groq API: {exc}") from exc

    data = response.json()
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError) as exc:
        raise AIServiceError(f"Unexpected Groq API response shape: {data}") from exc


async def explain_error(source: str, error_message: str) -> ExplainErrorResponse:
    """Explain a compiler diagnostic in plain English and suggest a fix."""

    system_prompt = (
        "You are a senior DevOps engineer explaining OpsPilot DSL compiler "
        "errors to another engineer. Be concise and concrete. "
        "Respond with exactly two sections: 'EXPLANATION:' followed by a "
        "one-to-two sentence plain-English explanation, then 'FIX:' "
        "followed by the corrected line(s) of DSL only.\n\n" + _DSL_REFERENCE
    )
    user_prompt = f"Source:\n{source}\n\nError:\n{error_message}"

    raw = await _chat_completion(system_prompt, user_prompt)

    explanation = raw
    suggested_fix: str | None = None
    if "FIX:" in raw:
        explanation_part, fix_part = raw.split("FIX:", 1)
        explanation = explanation_part.replace("EXPLANATION:", "").strip()
        suggested_fix = fix_part.strip()

    return ExplainErrorResponse(explanation=explanation, suggested_fix=suggested_fix)


async def generate_dsl_from_description(description: str) -> GenerateDslResponse:
    """Generate OpsPilot DSL source from a plain-English description.

    The generated source is run back through the real compiler pipeline
    before being returned, so the response always reports whether the
    AI's output actually compiles -- never a blind pass-through.
    """

    system_prompt = (
        "You translate plain-English infrastructure descriptions into valid "
        "OpsPilot DSL source code. Output ONLY the DSL source, no markdown "
        "fences, no commentary.\n\n" + _DSL_REFERENCE
    )

    dsl_source = await _chat_completion(system_prompt, description)
    dsl_source = dsl_source.strip().strip("`")
    if dsl_source.startswith("dsl\n"):
        dsl_source = dsl_source[len("dsl\n") :]

    diagnostics: list[Diagnostic] = []
    valid = True
    try:
        tokens = Lexer(dsl_source).tokenize()
        program = Parser(tokens, dsl_source).parse()
        SemanticAnalyzer(program).analyze()
    except OpsPilotError as exc:
        valid = False
        payload = exc.to_dict()
        diagnostics = [
            Diagnostic(
                type=str(payload["type"]),
                message=str(payload["message"]),
                line=payload["line"],
                column=payload["column"],
                source_line=payload["source_line"],
                formatted=str(payload["formatted"]),
            )
        ]

    return GenerateDslResponse(dsl_source=dsl_source, valid=valid, diagnostics=diagnostics)
