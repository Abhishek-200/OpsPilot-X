import type { Diagnostic } from "../lib/api";

interface DiagnosticsPanelProps {
  diagnostics: Diagnostic[];
  onExplain: (diagnostic: Diagnostic) => void;
  explainingIndex: number | null;
}

export default function DiagnosticsPanel({
  diagnostics,
  onExplain,
  explainingIndex,
}: DiagnosticsPanelProps) {
  if (diagnostics.length === 0) {
    return (
      <div className="flex items-center gap-2 px-4 py-3 text-sm text-signal-teal">
        <span className="inline-block h-2 w-2 rounded-full bg-signal-teal" />
        No errors. Program compiles cleanly.
      </div>
    );
  }

  return (
    <ul className="divide-y divide-hairline">
      {diagnostics.map((d, i) => (
        <li key={`${d.line}-${d.message}-${i}`} className="px-4 py-3">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="font-mono text-xs text-faint">
                {d.type}
                {d.line !== null ? ` · line ${d.line}${d.column !== null ? `:${d.column}` : ""}` : ""}
              </p>
              <p className="mt-1 text-sm text-signal-coral">{d.message}</p>
              {d.source_line !== null && (
                <pre className="mt-2 overflow-x-auto rounded bg-void px-3 py-2 font-mono text-xs text-dim">
                  {d.source_line}
                </pre>
              )}
            </div>
            <button
              onClick={() => onExplain(d)}
              disabled={explainingIndex === i}
              className="shrink-0 rounded border border-hairline px-2.5 py-1 font-mono text-xs text-signal-amber transition-colors hover:border-signal-amber hover:bg-signal-amber/10 disabled:opacity-50"
            >
              {explainingIndex === i ? "asking…" : "explain"}
            </button>
          </div>
        </li>
      ))}
    </ul>
  );
}
