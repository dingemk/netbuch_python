importScripts("https://cdn.jsdelivr.net/pyodide/v0.29.0/full/pyodide.js");

let py;
let channel;
let readMessage;
let uuidv4;
let running = false;

function request(method, payload = {}) {
  const id = uuidv4();
  postMessage({ type: "request", id, method, ...payload });
  const response = readMessage(channel, id);
  if (!response?.ok) throw new Error(response?.error || "Die Debugger-Verbindung wurde unterbrochen.");
  return response.value;
}

function toJSONValue(value) {
  if (value && typeof value.toJs === "function") {
    return value.toJs({ dict_converter: Object.fromEntries, create_pyproxies: false });
  }
  return value;
}

const bridge = {
  synchronous: true,
  checkpoint: json => request("checkpoint", { json }),
  input: json => request("input", { json }),
  pulse: () => request("pulse"),
  output: (text, error) => postMessage({ type: "output", text, error }),
  finished: json => postMessage({ type: "finished", json }),
  frame: json => postMessage({ type: "frame", json }),
  caption: text => postMessage({ type: "caption", text }),
  delay: ms => request("delay", { ms }),
};

function removeFiles(path) {
  for (const name of py.FS.readdir(path)) {
    if (name === "." || name === "..") continue;
    const file = `${path}/${name}`;
    if (py.FS.isDir(py.FS.lstat(file).mode)) {
      removeFiles(file);
      py.FS.rmdir(file);
    } else {
      py.FS.unlink(file);
    }
  }
}

function collectFiles(path = "/home/pyodide", files = []) {
  for (const name of py.FS.readdir(path)) {
    if (name === "." || name === ".." || name === "__pycache__") continue;
    const file = `${path}/${name}`;
    const stat = py.FS.lstat(file);
    if (py.FS.isDir(stat.mode)) collectFiles(file, files);
    else if (py.FS.isFile(stat.mode)) files.push({ path: file, data: py.FS.readFile(file) });
  }
  return files;
}

onmessage = async event => {
  const message = event.data;
  try {
    if (message.type === "init") {
      ({ readMessage, uuidv4 } = await import("../../vendor/sync-message/index.js"));
      channel = message.channel;
      py = await loadPyodide({
        indexURL: "https://cdn.jsdelivr.net/pyodide/v0.29.0/full/",
        toJsLiteralMap: true, convertNullToNone: true,
      });
      const turtle = Object.fromEntries(message.turtleNames.map(name => [name, (...args) =>
        request("turtle", { name, args: args.map(toJSONValue) })]));
      py.registerJsModule("turtle", turtle);
      py.registerJsModule("jturtle", turtle);
      py.registerJsModule("sas_bridge", Object.fromEntries(message.sasNames.map(name => [name, (...args) =>
        request("sas", { name, args: args.map(toJSONValue) })])));
      py.runPython("import os; os.chdir('/home/pyodide')");
      postMessage({ type: "ready", version: py.version });
    } else if (message.type === "run") {
      if (running) throw new Error("Es laeuft bereits ein Debugger-Programm.");
      running = true;
      let namespace;
      let runner;
      try {
        removeFiles("/home/pyodide");
        for (const file of message.files) {
          if (!file.path.startsWith("/home/pyodide/") || file.path.split("/").some(part => part === ".." || part === ".")) continue;
          py.FS.mkdirTree(py.PATH.dirname(file.path));
          py.FS.writeFile(file.path, file.data);
        }
        py.runPython(`
import sys
for name, module in list(sys.modules.items()):
    if str(getattr(module, '__file__', '')).startswith('/home/pyodide/'):
        sys.modules.pop(name, None)
`);
        await py.loadPackagesFromImports(message.source, { messageCallback: () => {} });
        if (py.loadedPackages["numpy-tests"] && !py.loadedPackages.numpy) {
          await py.loadPackage("numpy", { messageCallback: () => {} });
        }
        namespace = py.toPy({ __name__: "_netbuch_debugger" });
        py.runPython(message.engine, { globals: namespace });
        runner = namespace.get("run");
        runner(message.source, message.breakpoints, bridge);
        postMessage({ type: "done", files: collectFiles() });
      } finally {
        runner?.destroy();
        namespace?.destroy();
        running = false;
      }
    }
  } catch (error) {
    postMessage({ type: "error", message: error.message || String(error) });
  }
};
