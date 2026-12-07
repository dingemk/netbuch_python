import { makeServiceWorkerChannel, writeMessage } from "../vendor/sync-message/index.js";

let workerPromise = null;
let pygameRuntimePromise = null;
const checkedRuntimes = new WeakSet();

export async function getPygameDebuggerRuntime() {
  if (!pygameRuntimePromise) {
    pygameRuntimePromise = (async () => {
      const indexURL = "https://cdn.jsdelivr.net/pyodide/v314.0.7/full/";
      const { loadPyodide } = await import(indexURL + "pyodide.mjs");
      const py = await loadPyodide({ indexURL });
      py.registerJsModule("turtle", window.getTurtleAPI());
      py.registerJsModule("jturtle", window.getTurtleAPI());
      py.registerJsModule("sas_bridge", window.SaSBridge);
      return py;
    })().catch(error => { pygameRuntimePromise = null; throw error; });
  }
  return pygameRuntimePromise;
}

export function installDebuggerFiles(py, files) {
  const remove = path => {
    for (const name of py.FS.readdir(path)) {
      if (name === "." || name === "..") continue;
      const file = `${path}/${name}`;
      if (py.FS.isDir(py.FS.lstat(file).mode)) {
        remove(file);
        py.FS.rmdir(file);
      } else py.FS.unlink(file);
    }
  };
  remove("/home/pyodide");
  for (const file of files) {
    py.FS.mkdirTree(py.PATH.dirname(file.path));
    py.FS.writeFile(file.path, file.data);
  }
  py.runPython(`
import sys
for name, module in list(sys.modules.items()):
    if str(getattr(module, '__file__', '')).startswith('/home/pyodide/'):
        sys.modules.pop(name, None)
`);
}

export async function checkDebuggerSuspension(py) {
  if (checkedRuntimes.has(py)) return;
  const namespace = py.toPy({ __name__: "_netbuch_debug_probe" });
  let probe;
  try {
    py.runPython(`
import asyncio
import sys
import types
from pyodide.ffi import can_run_sync, run_sync

def check():
    if not can_run_sync():
        return False
    filename = "<netbuch-debug-probe>"
    def trace(frame, event, arg):
        if frame.f_code.co_filename != filename:
            return None
        if event == "line":
            run_sync(asyncio.sleep(0))
        return trace
    program = types.FunctionType(compile("value = 1\\nvalue += 1\\n", filename, "exec"), {})
    previous = sys.gettrace()
    try:
        sys.settrace(trace)
        program()
    finally:
        sys.settrace(previous)
    return True
`, { globals: namespace });
    probe = namespace.get("check");
    if (!await probe.callPromising()) throw new Error("JSPI nicht verfuegbar");
    checkedRuntimes.add(py);
  } catch (error) {
    try { py.runPython("import sys; sys.settrace(None)"); } catch {}
    throw new Error("Dieser Browser kann Python noch nicht schrittweise pausieren. Bitte einen aktuellen Browser verwenden.", { cause: error });
  } finally {
    probe?.destroy();
    namespace.destroy();
  }
}

async function prepareChannel() {
  if (!window.isSecureContext || !("serviceWorker" in navigator)) {
    throw new Error("Der iPad-Debugger benoetigt eine HTTPS-Adresse. Eine normale HTTP-Adresse im lokalen Netzwerk reicht nicht aus.");
  }
  const url = new URL("../debugger-service-worker.js", import.meta.url);
  let registration;
  try {
    registration = await navigator.serviceWorker.register(url, { type: "module", updateViaCache: "none" });
    await navigator.serviceWorker.ready;
    if (navigator.serviceWorker.controller?.scriptURL !== url.href) {
      await new Promise((resolve, reject) => {
        const check = () => {
          if (navigator.serviceWorker.controller?.scriptURL === url.href) {
            clearTimeout(timer);
            navigator.serviceWorker.removeEventListener("controllerchange", check);
            resolve();
          }
        };
        const timer = setTimeout(() => {
          navigator.serviceWorker.removeEventListener("controllerchange", check);
          reject(new Error("Die Debugger-Verbindung ist noch nicht bereit. Bitte die Seite neu laden."));
        }, 10000);
        navigator.serviceWorker.addEventListener("controllerchange", check);
        check();
      });
    }
  } catch (error) {
    throw new Error("Die iPad-Debugger-Verbindung konnte nicht eingerichtet werden. Bitte die HTTPS-Seite neu laden.", { cause: error });
  }
  return makeServiceWorkerChannel({ scope: registration.scope, timeout: 10000 });
}

class DebugWorker {
  constructor(channel) {
    this.channel = channel;
    this.worker = new Worker(new URL("workers/debug-worker.js?v=numpy-autoload-13", import.meta.url));
    this.pendingRun = null;
    this.dead = false;
    this.bridge = null;
    this.turtle = window.getTurtleAPI();
    this.ready = new Promise((resolve, reject) => {
      this.resolveReady = resolve;
      this.rejectReady = reject;
    });
    this.worker.addEventListener("message", event => void this.onMessage(event.data));
    this.worker.addEventListener("error", event => this.fail(new Error(event.message || "Der Debugger-Hintergrundprozess wurde beendet.")));
    this.worker.postMessage({ type: "init", channel, turtleNames: Object.keys(this.turtle), sasNames: Object.keys(window.SaSBridge || {}) });
  }

  fail(error) {
    this.dead = true;
    this.worker.terminate();
    this.rejectReady(error);
    this.pendingRun?.reject(error);
    this.pendingRun = null;
  }

  async onMessage(message) {
    if (message.type === "ready") {
      this.version = message.version;
      this.resolveReady(this);
    } else if (message.type === "error") {
      this.fail(new Error(message.message));
    } else if (message.type === "output") {
      this.bridge?.output(message.text, message.error);
    } else if (message.type === "finished") {
      this.finished = message.json;
    } else if (message.type === "frame") {
      this.bridge?.frame(message.json);
    } else if (message.type === "caption") {
      this.bridge?.caption(message.text);
    } else if (message.type === "done") {
      this.pendingRun?.resolve({ files: message.files, snapshot: this.finished });
      this.pendingRun = null;
    } else if (message.type === "request") {
      let response;
      try {
        let value;
        if (message.method === "turtle") {
          if (!Object.hasOwn(this.turtle, message.name)) throw new Error("Unbekannter Turtle-Befehl");
          value = this.turtle[message.name](...message.args);
          window.turtleFlush?.();
        } else if (message.method === "sas") {
          if (!Object.hasOwn(window.SaSBridge, message.name)) throw new Error("Unbekannter SaS-Befehl");
          value = window.SaSBridge[message.name](...message.args);
        } else if (message.method === "delay") {
          await this.bridge.delay(message.ms);
        } else if (["checkpoint", "input", "pulse"].includes(message.method)) {
          value = await this.bridge[message.method](message.json);
        } else {
          throw new Error("Unbekannte Debugger-Anfrage");
        }
        response = { ok: true, value: value ?? null };
      } catch (error) {
        response = { ok: false, error: error.message || String(error) };
      }
      if (this.dead) return;
      try { await writeMessage(this.channel, response, message.id); }
      catch (error) { this.fail(error); }
    }
  }

  async run(source, breakpoints, bridge, engine, files) {
    await this.ready;
    if (this.dead) throw new Error("Die Debugger-Verbindung wurde beendet.");
    if (this.pendingRun) throw new Error("Es laeuft bereits ein Debugger-Programm.");
    this.bridge = bridge;
    this.finished = null;
    return new Promise((resolve, reject) => {
      this.pendingRun = { resolve, reject };
      this.worker.postMessage({ type: "run", source, breakpoints, engine, files });
    });
  }
}

export async function getIPadDebugWorker() {
  if (!workerPromise) {
    workerPromise = (async () => {
      const client = new DebugWorker(await prepareChannel());
      await client.ready;
      return client;
    })().catch(error => { workerPromise = null; throw error; });
  }
  const client = await workerPromise;
  if (client.dead) {
    workerPromise = null;
    return getIPadDebugWorker();
  }
  return client;
}

export function collectDebuggerFiles(host) {
  const files = [];
  const visit = path => {
    for (const name of host.FS.readdir(path)) {
      if (name === "." || name === ".." || name === "__pycache__") continue;
      const file = `${path}/${name}`;
      const stat = host.FS.lstat(file);
      if (host.FS.isDir(stat.mode)) visit(file);
      else if (host.FS.isFile(stat.mode)) files.push({ path: file, data: host.FS.readFile(file) });
    }
  };
  visit("/home/pyodide");
  for (const [name, module] of Object.entries(window.__lastExampleCtx?.modules || {})) {
    const path = `/home/pyodide/${name}.py`;
    if (/^[A-Za-z_]\w*$/.test(name) && !files.some(file => file.path === path)) {
      files.push({ path, data: new TextEncoder().encode(module.code) });
    }
  }
  return files;
}

export function commitDebuggerFiles(host, before, after) {
  const equal = (a, b) => a === b || !!a && !!b && a.length === b.length && a.every((value, index) => value === b[index]);
  const previous = new Map(before.map(file => [file.path, file.data]));
  const next = new Map(after.map(file => [file.path, file.data]));
  for (const path of new Set([...previous.keys(), ...next.keys()])) {
    if (!path.startsWith("/home/pyodide/") || path.split("/").some(part => part === ".." || part === ".")) continue;
    const original = previous.get(path);
    const data = next.get(path);
    if (equal(original, data)) continue;
    let current;
    try { current = host.FS.readFile(path); } catch {}
    // Preserve changes made through the upload UI while the debugger was paused.
    if (!equal(current, original)) continue;
    if (data) {
      host.FS.mkdirTree(path.slice(0, path.lastIndexOf("/")));
      host.FS.writeFile(path, data);
    } else if (current) {
      host.FS.unlink(path);
    }
  }
  window.refreshFileList?.();
}
