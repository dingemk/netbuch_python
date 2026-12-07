// Classic Worker
importScripts("https://cdn.jsdelivr.net/pyodide/v0.29.0/full/pyodide.js");
console.log("[WK] Worker gestartet! self =", typeof self, "importScripts" in self ? "Classic" : "Module");
const postOK = (id, result=null)=>postMessage({id, ok:true, result});
const postERR = (id, err)=>postMessage({id, ok:false, error:{message:String(err?.message||err), stack:String(err?.stack||"")}});

let pyodide = null;
let syntaxSource;
let pending = Promise.resolve();

// Package loading yields to the event loop; syntax checks must not re-enter Python then.
onmessage = (e) => {
  const m = e.data || {};
  if (m.type === "interrupt") return postOK(m.id, "noop");
  pending = pending.then(() => handleMessage(m));
};

async function handleMessage(m) {
  try {
    if (m.type === "init") {
      pyodide = await loadPyodide({ 
        indexURL: "https://cdn.jsdelivr.net/pyodide/v0.29.0/full/",
        // Übergang: altes Verhalten beibehalten
        toJsLiteralMap: true,      // 0.29: dict -> Map-ähnlich wie früher
        convertNullToNone: true    // 0.28: JS null wieder als None
       });
      pyodide.setStdout({ batched: (t)=> t && postMessage({event:"stdout", text:String(t)}) });
      pyodide.setStderr({ batched: (t)=> t && postMessage({event:"stderr", text:String(t)}) });
      return postOK(m.id, "ready");
    }
    if (m.type === "loadPackages") {
      const pkgs = Array.isArray(m.packages)?m.packages:[];
      if (pkgs.length) await pyodide.loadPackage(pkgs);
      return postOK(m.id, "packages loaded");
    }
    if (m.type === "checkSyntax") {
      if (!syntaxSource) {
        const response = await fetch(new URL("../python-syntax.py.txt", self.location.href));
        if (!response.ok) throw new Error("Syntaxpruefung konnte nicht geladen werden.");
        syntaxSource = await response.text();
      }
      const namespace = pyodide.toPy({ source: String(m.code || "") });
      try {
        return postOK(m.id, pyodide.runPython(syntaxSource + "\ncheck(source)", { globals: namespace }));
      } finally {
        namespace.destroy();
      }
    }
    if (m.type === "run") {
      const code = String(m.code || "");
      await pyodide.loadPackagesFromImports(code, { messageCallback: () => {} });
      // Pyodide 0.29 maps both numpy and numpy-tests to the numpy import.
      if (pyodide.loadedPackages["numpy-tests"] && !pyodide.loadedPackages.numpy) {
        await pyodide.loadPackage("numpy", { messageCallback: () => {} });
      }
      const result = await pyodide.runPythonAsync(code);
      return postOK(m.id, result);
    }
    if (m.type === "reset") {
      pyodide = await loadPyodide({ indexURL: "https://cdn.jsdelivr.net/pyodide/v0.29.0/full/" });
      return postOK(m.id, "reset");
    }
    return postERR(m.id, new Error("unknown type: "+m.type));
  } catch (err) {
    return postERR(m.id, err);
  }
}
