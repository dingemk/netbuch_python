(function () {
  "use strict";

  const $ = id => document.getElementById(id);
  const panel = $("debug-panel");
  const activeStates = new Set(["loading", "running", "paused", "input", "stopping"]);
  let state = "idle";
  let editor = null;
  let breakpoints = new Set();
  let snapshot = { line: 0, frames: [], globals: [] };
  let frameIndex = 0;
  let previousValues = new Map();
  let pendingStep = null;
  let pendingInput = null;
  let session = null;
  let stopRequested = false;
  let moduleSource = null;
  let inspectorTab = "variables";
  let runtimeVersion = null;
  let backend = null;
  let sessionSource = "";

  function active() { return activeStates.has(state); }

  function markLine() {
    editor?.setDebugState?.(panel.hidden ? 0 : snapshot.line, [...breakpoints]);
  }

  function setState(next, message) {
    state = next;
    $("debug-status").textContent = message;
    $("debug-status").dataset.state = state;
    $("debug-icon").classList.toggle("active", !panel.hidden);
    $("debug-icon").setAttribute("aria-pressed", String(!panel.hidden));
    $("debug-start").disabled = active();
    for (const id of ["debug-over", "debug-into", "debug-continue"]) $(id).disabled = state !== "paused";
    $("debug-out").disabled = state !== "paused" || snapshot.frames.length < 2;
    $("debug-stop").disabled = !active() || state === "stopping";
    $("run-icon").disabled = active() || $("device-select").value !== "none";
    $("debug-input-form").hidden = state !== "input";
    editor?.updateOptions?.({ readOnly: active() });
    markLine();
  }

  function renderVariables(compare = false) {
    const globals = $("debug-scope").value === "global";
    const frame = snapshot.frames[frameIndex];
    const values = globals ? snapshot.globals : frame?.locals || snapshot.globals;
    const scope = globals ? "global" : frame?.id || "main";
    const nextValues = new Map(previousValues);
    const rows = [];
    for (const variable of values) {
      const key = scope + ":" + variable.name;
      const signature = variable.type + ":" + variable.value;
      const row = document.createElement("tr");
      if (compare && previousValues.get(key) !== signature) row.className = "debug-value-changed";
      for (const value of [variable.name, variable.type, variable.value]) {
        const cell = document.createElement("td");
        cell.textContent = value;
        row.append(cell);
      }
      nextValues.set(key, signature);
      rows.push(row);
    }
    if (compare) previousValues = nextValues;
    $("debug-variables-body").replaceChildren(...rows);
    $("debug-empty").hidden = values.length > 0;
  }

  function renderStack() {
    const rows = snapshot.frames.map((frame, index) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "debug-stack-frame";
      button.setAttribute("aria-pressed", String(index === frameIndex));
      const name = document.createElement("span");
      name.textContent = frame.name;
      const line = document.createElement("span");
      line.textContent = "Zeile " + frame.line;
      button.append(name, line);
      button.addEventListener("click", () => {
        frameIndex = index;
        $("debug-scope").value = "local";
        renderVariables();
        renderStack();
      });
      return button;
    });
    if (!rows.length) {
      const empty = document.createElement("p");
      empty.className = "debug-stack-empty";
      empty.textContent = "Keine aktiven Aufrufe";
      rows.push(empty);
    }
    $("debug-stack").replaceChildren(...rows);
  }

  function showSnapshot(data, compare = true) {
    snapshot = data;
    frameIndex = 0;
    renderVariables(compare);
    renderStack();
    markLine();
  }

  function command(action) {
    return JSON.stringify({ action, breakpoints: [...breakpoints] });
  }

  function output(text, error = false) {
    const node = document.createElement("span");
    node.textContent = String(text);
    if (error) node.className = "text-danger";
    $("output").append(node);
    $("output").scrollTop = $("output").scrollHeight;
  }

  const bridge = {
    synchronous: false,
    checkpoint(json) {
      if (stopRequested) return Promise.resolve(command("stop"));
      const data = JSON.parse(json);
      return new Promise(resolve => {
        pendingStep = resolve;
        queueMicrotask(() => {
          if (stopRequested) { pendingStep = null; resolve(command("stop")); return; }
          window.turtleFlush?.();
          showSnapshot(data);
          setState("paused", "Angehalten · Zeile " + snapshot.line);
        });
      });
    },
    pulse() {
      return new Promise(resolve => setTimeout(() => resolve(command(stopRequested ? "stop" : "continue")), 0));
    },
    input(prompt) {
      if (stopRequested) return Promise.resolve(command("stop"));
      setState("input", "Wartet auf Eingabe");
      $("debug-input-label").textContent = prompt || "Eingabe";
      $("debug-input").value = "";
      $("debug-input").focus();
      return new Promise(resolve => { pendingInput = resolve; });
    },
    output,
    finished(json) {
      window.turtleFlush?.();
      showSnapshot(JSON.parse(json));
      if (snapshot.state === "error") {
        window.reportPythonError(snapshot.message, { userCode: sessionSource, prefixLines: 0, line: snapshot.line });
      }
      const message = snapshot.state === "error" ? window.NetbuchPythonErrors.formatText(snapshot.message) : snapshot.message;
      setState(snapshot.state, message + (snapshot.state === "error" && snapshot.line ? " · Zeile " + snapshot.line : ""));
    },
  };

  async function start() {
    await window.__deviceChangeReady;
    if (active()) return;
    panel.hidden = false;
    if (!editor) {
      setState("error", "Der Editor ist noch nicht bereit.");
      return;
    }
    if ($("device-select").value !== "none") {
      setState("error", "Zum Debuggen bitte „keine Hardware“ auswählen.");
      return;
    }
    if (window.__pythonRunActive) {
      setState("error", "Es läuft noch ein Programm. Bitte zuerst beenden.");
      return;
    }
    const code = editor.getValue();
    if (!code.trim()) {
      setState("idle", "Kein Programm im Editor");
      return;
    }
    stopRequested = false;
    sessionSource = code;
    window.dispatchEvent(new Event("netbuch:program-start"));
    previousValues.clear();
    showSnapshot({ line: 0, frames: [], globals: [] });
    setState("loading", "Python wird vorbereitet ...");
    // Assign the session before the first await so Stop also works during loading.
    session = (async () => {
      let py;
      let runner;
      let namespace;
      let graphics;
      try {
        window.__debugGraphicsView?.dispose();
        const prepared = await window.preparePythonDebugger(code);
        if (prepared.graphics) {
          const { createDebuggerGraphics } = await import(new URL("lib/debugger-graphics.js?v=safari-focus-9", document.baseURI));
          graphics = createDebuggerGraphics();
          bridge.frame = graphics.frame;
          bridge.caption = graphics.caption;
          bridge.dimensions = graphics.dimensions;
        }
        bridge.delay = ms => new Promise(resolve => setTimeout(resolve, ms));
        py = prepared.py;
        runtimeVersion = py?.version || prepared.client.version;
        backend = prepared.client ? "worker" : "main";
        if (stopRequested) return;
        if (!moduleSource) {
          const response = await fetch(new URL("lib/python-debugger.py.txt?v=builtins-5", document.baseURI));
          if (!response.ok) throw new Error("Debugger konnte nicht geladen werden (" + response.status + ").");
          moduleSource = await response.text();
        }
        if (stopRequested) return;
        if (prepared.client) {
          $("output").replaceChildren();
          setState("running", "Läuft ...");
          const result = await prepared.client.run(prepared.source, JSON.stringify([...breakpoints]), bridge, moduleSource, prepared.files);
          prepared.commit(result.files);
          bridge.finished(result.snapshot);
          return;
        }
        namespace = py.toPy({ __name__: "_netbuch_debugger" });
        py.runPython(moduleSource, { globals: namespace });
        runner = namespace.get("run");
        if (stopRequested) return;
        $("output").replaceChildren();
        setState("running", "Läuft ...");
        await runner.callPromising(prepared.source, JSON.stringify([...breakpoints]), bridge);
        prepared.commit?.();
      } catch (error) {
        const message = error.message || String(error);
        output(message + "\n", true);
        setState("error", message);
      } finally {
        pendingStep = null;
        pendingInput = null;
        runner?.destroy();
        namespace?.destroy();
        if (active()) setState("stopped", "Gestoppt");
        editor?.updateOptions?.({ readOnly: false });
        session = null;
      }
    })();
    await session;
  }

  function resume(action) {
    if (state !== "paused" || !pendingStep) return;
    const resolve = pendingStep;
    pendingStep = null;
    snapshot.line = 0;
    setState("running", "Läuft ...");
    if (action === "continue") window.__debugGraphicsView?.focus();
    resolve(command(action));
  }

  async function stop() {
    if (!active()) return;
    stopRequested = true;
    const runningSession = session;
    setState("stopping", "Wird gestoppt ...");
    if (pendingStep) { pendingStep(command("stop")); pendingStep = null; }
    if (pendingInput) { pendingInput(command("stop")); pendingInput = null; }
    await runningSession;
  }

  async function reset() {
    await stop();
    panel.hidden = true;
    breakpoints.clear();
    snapshot = { line: 0, frames: [], globals: [] };
    frameIndex = 0;
    previousValues.clear();
    $("debug-input").value = "";
    renderVariables();
    renderStack();
    setState("idle", "Bereit");
  }

  function attachEditor(adapter) {
    editor = adapter;
    editor.onDebugBreakpoint?.(line => {
      if (breakpoints.has(line)) breakpoints.delete(line);
      else breakpoints.add(line);
      markLine();
    });
    editor.onDidChangeModelContent?.(() => {
      breakpoints.clear();
      snapshot.line = 0;
      if (active()) void stop();
      markLine();
    });
    markLine();
  }

  function selectTab(tab) {
    inspectorTab = tab;
    for (const name of ["variables", "stack"]) {
      $("debug-" + name).hidden = name !== tab;
      $("debug-" + name + "-tab").setAttribute("aria-selected", String(name === tab));
    }
    $("debug-scope").hidden = tab !== "variables";
  }

  $("debug-icon").addEventListener("click", () => {
    window.bootstrap?.Tooltip.getInstance($("debug-icon"))?.hide();
    $("debug-icon").blur();
    panel.hidden = false;
    if (!active()) void start();
    else setState(state, $("debug-status").textContent);
  });
  $("debug-start").addEventListener("click", () => void start());
  $("debug-over").addEventListener("click", () => resume("over"));
  $("debug-into").addEventListener("click", () => resume("into"));
  $("debug-out").addEventListener("click", () => resume("out"));
  $("debug-continue").addEventListener("click", () => resume("continue"));
  $("debug-stop").addEventListener("click", () => void stop());
  $("debug-close").addEventListener("click", async () => {
    await stop();
    panel.hidden = true;
    snapshot.line = 0;
    setState("idle", "Bereit");
  });
  $("debug-scope").addEventListener("change", () => renderVariables());
  for (const tab of ["variables", "stack"]) {
    $("debug-" + tab + "-tab").addEventListener("click", () => selectTab(tab));
    $("debug-" + tab + "-tab").addEventListener("keydown", event => {
      if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
      event.preventDefault();
      selectTab(inspectorTab === "variables" ? "stack" : "variables");
      $("debug-" + inspectorTab + "-tab").focus();
    });
  }
  $("debug-input-form").addEventListener("submit", event => {
    event.preventDefault();
    if (!pendingInput) return;
    const value = $("debug-input").value;
    const resolve = pendingInput;
    pendingInput = null;
    output($("debug-input-label").textContent + value + "\n");
    setState("running", "Läuft ...");
    resolve(JSON.stringify({ action: "input", value }));
  });
  window.addEventListener("netbuch:editor-ready", event => attachEditor(event.detail));
  if (window.editor) attachEditor(window.editor);
  window.NetbuchDebugger = { start, stop, reset, get state() { return state; }, get runtimeVersion() { return runtimeVersion; }, get backend() { return backend; } };
  setState("idle", "Bereit");
  renderVariables();
  renderStack();
})();
