import { useCallback, useEffect, useRef, useState } from "react";
import DslEditor from "./components/DslEditor";
import OutputPanel from "./components/OutputPanel";
import DiagnosticsPanel from "./components/DiagnosticsPanel";
import SummaryPanel from "./components/SummaryPanel";
import AiPanel from "./components/AiPanel";
import { api, ApiError, type CompileResponse, type Diagnostic } from "./lib/api";

const DEFAULT_SOURCE = `project "Production"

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
`;

type RightTab = "summary" | "diagnostics" | "ai";

export default function App() {
  const [source, setSource] = useState(DEFAULT_SOURCE);
  const [summary, setSummary] = useState<CompileResponse | null>(null);
  const [files, setFiles] = useState<Record<string, string>>({});
  const [rightTab, setRightTab] = useState<RightTab>("diagnostics");
  const [compiling, setCompiling] = useState(false);
  const [explainingIndex, setExplainingIndex] = useState<number | null>(null);
  const [explanation, setExplanation] = useState<string | null>(null);
  const [serverError, setServerError] = useState<string | null>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const diagnostics: Diagnostic[] = summary?.diagnostics ?? [];

  const runCompile = useCallback(async (src: string) => {
    setCompiling(true);
    setServerError(null);
    try {
      const result = await api.compile(src);
      setSummary(result);
    } catch (err) {
      setServerError(err instanceof Error ? err.message : "Failed to reach backend");
    } finally {
      setCompiling(false);
    }
  }, []);

  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      void runCompile(source);
    }, 500);
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleChange = (value: string) => {
    setSource(value);
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      void runCompile(value);
    }, 500);
  };

  const handleGenerateArtifacts = async () => {
    setCompiling(true);
    setServerError(null);
    try {
      const result = await api.generate(source);
      if (result.valid) {
        setFiles(result.files);
        setRightTab("summary");
      } else {
        setSummary((prev) => (prev ? { ...prev, diagnostics: result.diagnostics, valid: false } : prev));
        setRightTab("diagnostics");
      }
    } catch (err) {
      setServerError(err instanceof Error ? err.message : "Failed to reach backend");
    } finally {
      setCompiling(false);
    }
  };

  const handleDownload = () => {
    void (async () => {
      try {
        const response = await fetch(api.downloadZipUrl(), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ source }),
        });
        if (!response.ok) {
          setServerError("Fix compile errors before downloading.");
          setRightTab("diagnostics");
          return;
        }
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = "opspilot-infrastructure.zip";
        link.click();
        URL.revokeObjectURL(url);
      } catch {
        setServerError("Failed to reach backend for download.");
      }
    })();
  };

  const handleExplain = async (diagnostic: Diagnostic, index: number) => {
    setExplainingIndex(index);
    setExplanation(null);
    try {
      const result = await api.explainError(source, diagnostic.message);
      setExplanation(
        result.explanation + (result.suggested_fix ? `\n\nSuggested fix:\n${result.suggested_fix}` : "")
      );
    } catch (err) {
      if (err instanceof ApiError && err.status === 503) {
        setExplanation("AI features aren't configured on this server (missing GROQ_API_KEY).");
      } else {
        setExplanation("Couldn't reach the AI service.");
      }
    } finally {
      setExplainingIndex(null);
    }
  };

  return (
    <div className="flex h-screen flex-col">
      <header className="flex items-center justify-between border-b border-hairline bg-panel px-5 py-3">
        <div className="flex items-center gap-3">
          <div className="flex h-7 w-7 items-center justify-center rounded bg-signal-teal/15 font-mono text-sm font-bold text-signal-teal">
            ⌁
          </div>
          <div>
            <h1 className="font-mono text-sm font-semibold text-ink">OpsPilot X</h1>
            <p className="font-mono text-[10px] text-faint">AI-powered DevOps DSL compiler</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge compiling={compiling} valid={summary?.valid ?? null} error={serverError} />
          <button
            onClick={handleGenerateArtifacts}
            disabled={compiling}
            className="rounded border border-hairline px-3 py-1.5 font-mono text-xs text-ink transition-colors hover:border-signal-teal hover:text-signal-teal disabled:opacity-40"
          >
            compile → generate
          </button>
          <button
            onClick={handleDownload}
            className="rounded bg-signal-amber px-3 py-1.5 font-mono text-xs font-semibold text-void transition-opacity hover:opacity-90"
          >
            download .zip
          </button>
        </div>
      </header>

      <main className="grid min-h-0 flex-1 grid-cols-[1.1fr_0.9fr]">
        <section className="flex min-h-0 flex-col border-r border-hairline">
          <div className="border-b border-hairline bg-panel px-4 py-1.5 font-mono text-[11px] text-faint">
            main.ops
          </div>
          <div className="min-h-0 flex-1">
            <DslEditor value={source} onChange={handleChange} diagnostics={diagnostics} />
          </div>
        </section>

        <section className="grid min-h-0 grid-rows-[auto_1fr]">
          <div className="flex border-b border-hairline bg-panel">
            {(["diagnostics", "summary", "ai"] as RightTab[]).map((tab) => (
              <button
                key={tab}
                onClick={() => setRightTab(tab)}
                className={`px-4 py-2 font-mono text-xs transition-colors ${
                  rightTab === tab
                    ? "border-b-2 border-signal-teal text-signal-teal"
                    : "text-dim hover:text-ink"
                }`}
              >
                {tab}
                {tab === "diagnostics" && diagnostics.length > 0 && (
                  <span className="ml-1.5 rounded-full bg-signal-coral/20 px-1.5 text-signal-coral">
                    {diagnostics.length}
                  </span>
                )}
              </button>
            ))}
          </div>
          <div className="min-h-0 overflow-y-auto">
            {rightTab === "diagnostics" && (
              <>
                <DiagnosticsPanel
                  diagnostics={diagnostics}
                  onExplain={(d) => {
                    const index = diagnostics.findIndex(
                      (item) => item === d || (item.line === d.line && item.message === d.message)
                    );
                    void handleExplain(d, index);
                  }}
                  explainingIndex={explainingIndex}
                />
                {explanation && (
                  <div className="mx-4 mb-4 rounded border border-hairline bg-panel px-3 py-2.5">
                    <p className="whitespace-pre-wrap font-mono text-xs text-dim">{explanation}</p>
                  </div>
                )}
              </>
            )}
            {rightTab === "summary" && <SummaryPanel summary={summary} />}
            {rightTab === "ai" && <AiPanel onDslGenerated={(dsl) => handleChange(dsl)} />}
          </div>
        </section>
      </main>

      <footer className="min-h-0 border-t border-hairline" style={{ height: "38%" }}>
        <OutputPanel files={files} />
      </footer>
    </div>
  );
}

function StatusBadge({
  compiling,
  valid,
  error,
}: {
  compiling: boolean;
  valid: boolean | null;
  error: string | null;
}) {
  if (error) {
    return (
      <span className="rounded-full bg-signal-coral/15 px-2.5 py-1 font-mono text-[11px] text-signal-coral">
        backend unreachable
      </span>
    );
  }
  if (compiling) {
    return (
      <span className="rounded-full bg-signal-amber/15 px-2.5 py-1 font-mono text-[11px] text-signal-amber">
        compiling…
      </span>
    );
  }
  if (valid === null) {
    return (
      <span className="rounded-full bg-hairline px-2.5 py-1 font-mono text-[11px] text-dim">idle</span>
    );
  }
  return valid ? (
    <span className="rounded-full bg-signal-teal/15 px-2.5 py-1 font-mono text-[11px] text-signal-teal">
      valid
    </span>
  ) : (
    <span className="rounded-full bg-signal-coral/15 px-2.5 py-1 font-mono text-[11px] text-signal-coral">
      errors
    </span>
  );
}
