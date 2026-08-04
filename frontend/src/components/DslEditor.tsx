import { useCallback, useRef } from "react";
import Editor, { OnMount, OnChange } from "@monaco-editor/react";
import type { Diagnostic } from "../lib/api";

const LANGUAGE_ID = "opspilot-dsl";

/**
 * Registers the OpsPilot DSL as a Monaco language: keyword/string/number
 * highlighting and a dark theme tuned to the app's signal-color palette.
 * Idempotent — Monaco no-ops if the language/theme id already exists,
 * which happens on React StrictMode's double-invoke in dev.
 */
function registerLanguage(monaco: typeof import("monaco-editor")) {
  const existing = monaco.languages.getLanguages().map((l) => l.id);
  if (!existing.includes(LANGUAGE_ID)) {
    monaco.languages.register({ id: LANGUAGE_ID });
    monaco.languages.setMonarchTokensProvider(LANGUAGE_ID, {
      keywords: [
        "project",
        "server",
        "container",
        "network",
        "volume",
        "service",
        "deploy",
      ],
      properties: ["os", "ip", "image", "port", "replicas", "env", "command", "depends_on"],
      tokenizer: {
        root: [
          [/#.*$/, "comment"],
          [/"([^"\\]|\\.)*"/, "string"],
          [/\b\d+(\.\d+)?\b/, "number"],
          [
            /[a-zA-Z_][\w-]*/,
            {
              cases: {
                "@keywords": "keyword",
                "@properties": "type.identifier",
                "@default": "identifier",
              },
            },
          ],
          [/[{}[\],:]/, "delimiter"],
        ],
      },
    });
  }

  monaco.editor.defineTheme("opspilot-dark", {
    base: "vs-dark",
    inherit: true,
    rules: [
      { token: "keyword", foreground: "E8A23D", fontStyle: "bold" },
      { token: "type.identifier", foreground: "4FD1B8" },
      { token: "string", foreground: "9ED0C6" },
      { token: "number", foreground: "F26D6D" },
      { token: "comment", foreground: "4C5D6C", fontStyle: "italic" },
      { token: "delimiter", foreground: "7C8FA0" },
    ],
    colors: {
      "editor.background": "#111820",
      "editor.foreground": "#E7EEF4",
      "editorLineNumber.foreground": "#4C5D6C",
      "editorLineNumber.activeForeground": "#7C8FA0",
      "editor.lineHighlightBackground": "#161F29",
      "editorCursor.foreground": "#4FD1B8",
      "editorGutter.background": "#111820",
      "editor.selectionBackground": "#4FD1B833",
    },
  });
}

interface DslEditorProps {
  value: string;
  onChange: (value: string) => void;
  diagnostics: Diagnostic[];
}

export default function DslEditor({ value, onChange, diagnostics }: DslEditorProps) {
  const monacoRef = useRef<typeof import("monaco-editor") | null>(null);
  const editorRef = useRef<import("monaco-editor").editor.IStandaloneCodeEditor | null>(null);

  const applyMarkers = useCallback((diags: Diagnostic[]) => {
    const monaco = monacoRef.current;
    const editor = editorRef.current;
    if (!monaco || !editor) return;
    const model = editor.getModel();
    if (!model) return;

    const markers: import("monaco-editor").editor.IMarkerData[] = diags
      .filter((d) => d.line !== null)
      .map((d) => ({
        severity: monaco.MarkerSeverity.Error,
        message: d.message,
        startLineNumber: d.line ?? 1,
        endLineNumber: d.line ?? 1,
        startColumn: d.column ?? 1,
        endColumn: (d.column ?? 1) + 1,
      }));

    monaco.editor.setModelMarkers(model, "opspilot", markers);
  }, []);

  const handleMount: OnMount = (editor, monaco) => {
    monacoRef.current = monaco;
    editorRef.current = editor;
    registerLanguage(monaco);
    monaco.editor.setTheme("opspilot-dark");
    applyMarkers(diagnostics);
  };

  const handleChange: OnChange = (newValue) => {
    onChange(newValue ?? "");
  };

  // Re-apply markers whenever the parent passes fresh diagnostics (i.e.
  // after every compile), independent of typing.
  applyMarkers(diagnostics);

  return (
    <Editor
      height="100%"
      language={LANGUAGE_ID}
      value={value}
      onMount={handleMount}
      onChange={handleChange}
      theme="opspilot-dark"
      options={{
        fontFamily: "'IBM Plex Mono', monospace",
        fontSize: 14,
        minimap: { enabled: false },
        scrollBeyondLastLine: false,
        renderLineHighlight: "all",
        padding: { top: 16, bottom: 16 },
        tabSize: 2,
        automaticLayout: true,
      }}
    />
  );
}
