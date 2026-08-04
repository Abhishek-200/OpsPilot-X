import { useState } from "react";
import { api, ApiError } from "../lib/api";

interface AiPanelProps {
  onDslGenerated: (dsl: string) => void;
}

export default function AiPanel({ onDslGenerated }: AiPanelProps) {
  const [description, setDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const handleGenerate = async () => {
    if (!description.trim() || loading) return;
    setLoading(true);
    setError(null);
    setNotice(null);
    try {
      const result = await api.generateDsl(description);
      onDslGenerated(result.dsl_source);
      setNotice(
        result.valid
          ? "Generated and compiled cleanly — applied to the editor."
          : "Generated, but it didn't compile cleanly — applied anyway, check diagnostics."
      );
    } catch (err) {
      if (err instanceof ApiError && err.status === 503) {
        setError("AI features aren't configured on this server (missing GROQ_API_KEY).");
      } else {
        setError("Couldn't generate DSL. Try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-full flex-col gap-3 p-4">
      <div>
        <p className="font-mono text-xs uppercase tracking-wide text-faint">describe it</p>
        <p className="mt-1 text-xs text-dim">
          Plain English in, OpsPilot DSL out — compiled and dropped straight into the editor.
        </p>
      </div>
      <textarea
        value={description}
        onChange={(e) => setDescription(e.target.value)}
        placeholder="e.g. a Python API on port 8000 with 3 replicas, backed by redis, deployed on an ubuntu server"
        rows={5}
        className="flex-1 resize-none rounded border border-hairline bg-void px-3 py-2 font-mono text-xs text-ink placeholder:text-faint focus:border-signal-teal focus:outline-none"
      />
      <button
        onClick={handleGenerate}
        disabled={loading || !description.trim()}
        className="rounded bg-signal-teal px-3 py-2 font-mono text-xs font-semibold text-void transition-opacity hover:opacity-90 disabled:opacity-40"
      >
        {loading ? "generating…" : "generate DSL"}
      </button>
      {error && <p className="text-xs text-signal-coral">{error}</p>}
      {notice && <p className="text-xs text-signal-teal">{notice}</p>}
    </div>
  );
}
