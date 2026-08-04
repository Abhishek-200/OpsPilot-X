import type { CompileResponse } from "../lib/api";

interface SummaryPanelProps {
  summary: CompileResponse | null;
}

export default function SummaryPanel({ summary }: SummaryPanelProps) {
  if (!summary || !summary.valid) {
    return (
      <div className="px-4 py-3 text-sm text-faint font-mono">// resolve errors to see summary</div>
    );
  }

  return (
    <div className="space-y-4 px-4 py-3 text-sm">
      <div>
        <p className="font-mono text-xs uppercase tracking-wide text-faint">project</p>
        <p className="text-ink">{summary.project_name ?? "—"}</p>
      </div>

      {summary.containers.length > 0 && (
        <div>
          <p className="font-mono text-xs uppercase tracking-wide text-faint mb-1.5">
            containers · {summary.containers.length}
          </p>
          <div className="space-y-1.5">
            {summary.containers.map((c) => (
              <div key={c.name} className="rounded border border-hairline bg-panel px-3 py-2">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-signal-teal">{c.name}</span>
                  <span className="font-mono text-xs text-dim">×{c.replicas}</span>
                </div>
                <p className="mt-0.5 font-mono text-xs text-dim">{c.image}</p>
                {c.port !== null && (
                  <p className="font-mono text-xs text-faint">port {c.port}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {summary.servers.length > 0 && (
        <div>
          <p className="font-mono text-xs uppercase tracking-wide text-faint mb-1.5">
            servers · {summary.servers.length}
          </p>
          {summary.servers.map((s) => (
            <p key={s.name} className="font-mono text-xs text-dim">
              {s.name} — {s.os ?? "unknown os"} — {s.ip ?? "no ip"}
            </p>
          ))}
        </div>
      )}

      <div className="grid grid-cols-2 gap-3">
        <div>
          <p className="font-mono text-xs uppercase tracking-wide text-faint">networks</p>
          <p className="text-xs text-dim">{summary.networks.join(", ") || "—"}</p>
        </div>
        <div>
          <p className="font-mono text-xs uppercase tracking-wide text-faint">volumes</p>
          <p className="text-xs text-dim">{summary.volumes.join(", ") || "—"}</p>
        </div>
        <div>
          <p className="font-mono text-xs uppercase tracking-wide text-faint">services</p>
          <p className="text-xs text-signal-teal">{summary.services.join(", ") || "—"}</p>
        </div>
        <div>
          <p className="font-mono text-xs uppercase tracking-wide text-faint">deployments</p>
          <p className="text-xs text-signal-amber">{summary.deployments.join(", ") || "—"}</p>
        </div>
      </div>
    </div>
  );
}
