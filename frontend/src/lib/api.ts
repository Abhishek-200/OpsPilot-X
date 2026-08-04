/**
 * Typed client for the OpsPilot X backend API. Every function mirrors one
 * FastAPI route exactly (see backend/app/api/*.py) so response shapes here
 * and Pydantic schemas there never drift apart silently.
 */

export interface Diagnostic {
  type: string;
  message: string;
  line: number | null;
  column: number | null;
  source_line: string | null;
  formatted: string;
}

export interface ValidateResponse {
  valid: boolean;
  diagnostics: Diagnostic[];
}

export interface ContainerSummary {
  name: string;
  image: string | null;
  port: number | null;
  replicas: number;
  env: Record<string, string>;
  command: string | null;
  depends_on: string[];
}

export interface ServerSummary {
  name: string;
  os: string | null;
  ip: string | null;
}

export interface CompileResponse {
  valid: boolean;
  project_name: string | null;
  servers: ServerSummary[];
  containers: ContainerSummary[];
  networks: string[];
  volumes: string[];
  services: string[];
  deployments: string[];
  diagnostics: Diagnostic[];
}

export interface GenerateResponse {
  valid: boolean;
  files: Record<string, string>;
  diagnostics: Diagnostic[];
}

export interface ExplainErrorResponse {
  explanation: string;
  suggested_fix: string | null;
}

export interface GenerateDslResponse {
  dsl_source: string;
  valid: boolean;
  diagnostics: Diagnostic[];
}

class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}

async function postJson<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!response.ok) {
    const text = await response.text();
    throw new ApiError(response.status, text || `Request to ${path} failed`);
  }

  return (await response.json()) as T;
}

export const api = {
  validate: (source: string) => postJson<ValidateResponse>("/api/validate", { source }),
  compile: (source: string) => postJson<CompileResponse>("/api/compile", { source }),
  generate: (source: string) => postJson<GenerateResponse>("/api/generate", { source }),
  explainError: (source: string, errorMessage: string) =>
    postJson<ExplainErrorResponse>("/api/ai/explain-error", {
      source,
      error_message: errorMessage,
    }),
  generateDsl: (description: string) =>
    postJson<GenerateDslResponse>("/api/ai/generate-dsl", { description }),
  downloadZipUrl: () => "/api/download",
};

export { ApiError };
