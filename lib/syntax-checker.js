export function mapSyntaxDiagnostic(source, transformed, diagnostic) {
  const lines = source.split(/\r?\n/);
  const parsedLines = transformed.split(/\r?\n/);
  const clampLine = number => Math.min(lines.length, Math.max(1, number || 1));
  const line = clampLine(diagnostic.line);
  let endLine = Math.max(line, clampLine(diagnostic.endLine));
  const columnAt = (number, offset) => Array.from(lines[number - 1]).slice(0, Math.max(0, (offset || 1) - 1)).join("").length + 1;
  let column = columnAt(line, diagnostic.column);
  let endColumn = columnAt(endLine, diagnostic.endColumn);
  // repeat expands within one line. Mark that original line rather than
  // pretending the inserted range()/for tokens exist in the editor.
  if (lines[line - 1] !== parsedLines[line - 1]) {
    column = lines[line - 1].search(/\S/) + 1 || 1;
    endLine = line;
    endColumn = lines[line - 1].length + 1;
  }
  if (endLine === line && endColumn <= column) {
    if (column > lines[line - 1].length) {
      const characters = Array.from(lines[line - 1]);
      column = Math.max(1, column - (characters.at(-1)?.length || 1));
    }
    const nextCharacter = Array.from(lines[line - 1].slice(column - 1))[0];
    endColumn = Math.min(lines[line - 1].length + 1, column + (nextCharacter?.length || 1));
  }
  const originalMessage = diagnostic.type + ": " + diagnostic.message;
  const message = globalThis.NetbuchPythonErrors?.format(diagnostic.type, diagnostic.message) || originalMessage;
  return { line, column, endLine, endColumn, message, originalMessage };
}

if (typeof window !== "undefined") {
  let editor;
  let timer;
  let revision = 0;
  let checkedRevision = -1;
  let inFlight = false;
  let diagnostics = [];
  let syntaxDiagnostics = [];
  let runtimeDiagnostic = null;
  let helperSource;
  let warned = false;
  let unsupportedWorker;
  const status = document.getElementById("syntax-status");
  const mainIsBusy = () => window.__pythonRunActive || ["loading", "running", "paused", "input", "stopping"].includes(window.NetbuchDebugger?.state);

  function show(next) {
    syntaxDiagnostics = next;
    render();
  }

  function render() {
    const next = runtimeDiagnostic ? [runtimeDiagnostic, ...syntaxDiagnostics] : syntaxDiagnostics;
    const message = next.map(item => "Zeile " + item.line + ": " + item.message).join("\n");
    const layoutChanged = status.hidden !== (next.length === 0) || status.textContent !== message;
    diagnostics = next;
    editor.setSyntaxDiagnostics(next);
    status.textContent = message;
    status.hidden = next.length === 0;
    if (layoutChanged) editor.layout();
  }

  function schedule() {
    revision++;
    clearTimeout(timer);
    runtimeDiagnostic = null;
    show([]);
    timer = setTimeout(check, 350);
  }

  async function check() {
    if (inFlight) return;
    if (!window.pyodideReady) { timer = setTimeout(check, 200); return; }
    const version = revision;
    const source = editor.getValue();
    if (!source.trim()) { checkedRevision = version; show([]); return; }
    inFlight = true;
    try {
      await window.pyodideReady;
      const transformed = window.extendPythonCode(source, { requireRepeatColon: true });
      let errors;
      const worker = window.pyWorkerClient;
      if (worker?.checkSyntax && worker !== unsupportedWorker) {
        try { errors = await worker.checkSyntax(transformed); }
        catch (error) {
          if (/unknown type.*checkSyntax/i.test(error.message)) unsupportedWorker = worker;
          if (!warned) { console.warn("[Syntaxpruefung] Hauptinterpreter-Fallback:", error); warned = true; }
        }
      }
      if (!Array.isArray(errors)) {
        // A fallback main runtime must not be re-entered during execution.
        if (mainIsBusy()) {
          timer = setTimeout(check, 500);
          return;
        }
        if (!helperSource) {
          const response = await fetch(new URL("python-syntax.py.txt", import.meta.url));
          if (!response.ok) throw new Error("Syntaxpruefung konnte nicht geladen werden.");
          helperSource = await response.text();
        }
        if (mainIsBusy()) { timer = setTimeout(check, 500); return; }
        const py = window.__mainPy || window.pyodide;
        const namespace = py.toPy({ source: transformed });
        try { errors = JSON.parse(py.runPython(helperSource + "\ncheck(source)", { globals: namespace })); }
        finally { namespace.destroy(); }
      }
      if (version === revision) {
        checkedRevision = version;
        show(errors.map(error => mapSyntaxDiagnostic(source, transformed, error)));
      }
    } catch (error) {
      if (!warned) { console.warn("[Syntaxpruefung]", error); warned = true; }
      if (version === revision) { checkedRevision = version; show([]); }
    } finally {
      inFlight = false;
      if (version !== revision) timer = setTimeout(check, 350);
    }
  }

  function attach(adapter) {
    if (typeof adapter?.setSyntaxDiagnostics !== "function" || typeof adapter.onDidChangeModelContent !== "function") return;
    if (editor === adapter) return;
    editor = adapter;
    editor.onDidChangeModelContent(schedule);
    schedule();
  }

  window.NetbuchSyntaxChecker = {
    get diagnostics() { return diagnostics; },
    get pending() { return checkedRevision !== revision; },
  };
  window.addEventListener("netbuch:program-start", () => {
    runtimeDiagnostic = null;
    if (editor) render();
  });
  window.addEventListener("netbuch:runtime-error", event => {
    const { userCode, line, message } = event.detail;
    if (!editor || userCode !== editor.getValue() || !Number.isInteger(line)) return;
    const text = userCode.split(/\r?\n/)[line - 1];
    if (line < 1 || text === undefined) return;
    runtimeDiagnostic = {
      line, column: Math.max(1, text.search(/\S/) + 1),
      endLine: line, endColumn: text.length + 1, message,
    };
    render();
  });
  window.addEventListener("netbuch:editor-ready", event => attach(event.detail));
  if (window.editor) attach(window.editor);
}
