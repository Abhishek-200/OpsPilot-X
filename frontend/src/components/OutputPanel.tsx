import { useState } from "react";
import Editor from "@monaco-editor/react";

interface OutputPanelProps {
  files: Record<string, string>;
}

const LANGUAGE_BY_EXTENSION: Record<string, string> = {
  yml: "yaml",
  yaml: "yaml",
  tf: "hcl",
  conf: "ini",
};

function languageFor(filename: string): string {
  const ext = filename.split(".").pop() ?? "";
  return LANGUAGE_BY_EXTENSION[ext] ?? "plaintext";
}

export default function OutputPanel({ files }: OutputPanelProps) {
  const filenames = Object.keys(files);
  const [active, setActive] = useState<string | null>(filenames[0] ?? null);

  if (filenames.length === 0) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-2 text-center px-6">
        <p className="font-mono text-sm text-faint">// no output yet</p>
        <p className="text-sm text-dim max-w-xs">
          Compile a valid program to generate Docker Compose, Kubernetes, Terraform, Nginx,
          and CI artifacts here.
        </p>
      </div>
    );
  }

  const activeFile = active ?? filenames[0];

  return (
    <div className="flex h-full flex-col">
      <div className="flex overflow-x-auto border-b border-hairline bg-panel">
        {filenames.map((name) => (
          <button
            key={name}
            onClick={() => setActive(name)}
            className={`whitespace-nowrap border-r border-hairline px-4 py-2 font-mono text-xs transition-colors ${
              name === activeFile
                ? "bg-raised text-signal-teal"
                : "text-dim hover:bg-raised/50 hover:text-ink"
            }`}
          >
            {name}
          </button>
        ))}
      </div>
      <div className="flex-1 min-h-0">
        <Editor
          height="100%"
          language={languageFor(activeFile)}
          value={files[activeFile]}
          theme="opspilot-dark"
          options={{
            readOnly: true,
            fontFamily: "'IBM Plex Mono', monospace",
            fontSize: 13,
            minimap: { enabled: false },
            scrollBeyondLastLine: false,
            padding: { top: 16, bottom: 16 },
            automaticLayout: true,
          }}
        />
      </div>
    </div>
  );
}
