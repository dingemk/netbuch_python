// Browser-side rendering shared by the main runtime and the iPad worker.
export function createDebuggerGraphics() {
  window.__debugGraphicsView?.dispose();
  let lastFrame = null;
  const abort = new AbortController();
  const wrap = document.getElementById("canvas-wrap");
  const removeKeyboardFocus = window.installPygameKeyboardFocus?.(document.getElementById("canvas"),
    () => lastFrame?.layer === "pygame" && window.NetbuchDebugger.state === "running");

  function draw(frame) {
    const canvas = document.getElementById(frame.layer === "mpl" ? "mplCanvas" : "canvas");
    if (!canvas) throw new Error("Die Grafik-Leinwand fehlt.");
    const bytes = Uint8ClampedArray.from(atob(frame.data), char => char.charCodeAt(0));
    if (canvas.width !== frame.width) canvas.width = frame.width;
    if (canvas.height !== frame.height) canvas.height = frame.height;
    canvas.getContext("2d").putImageData(new ImageData(bytes, frame.width, frame.height), 0, 0);
    canvas.style.display = "block";
    canvas.style.pointerEvents = "auto";
    if (frame.layer === "pygame") {
      canvas.style.position = "static";
      canvas.tabIndex = 0;
    }
    const titleHeight = frame.layer === "pygame" ? document.getElementById("pygame-titlebar").offsetHeight : 0;
    const scale = Math.min(1, Math.max(1, wrap.clientWidth - 4) / frame.width,
      Math.max(1, wrap.clientHeight - titleHeight - 4) / frame.height);
    const width = Math.max(1, Math.floor(frame.width * scale));
    canvas.style.width = width + "px";
    canvas.style.height = Math.round(width * frame.height / frame.width) + "px";
    canvas.style.objectFit = "contain";
    lastFrame = frame;
  }

  const observer = new ResizeObserver(() => { if (lastFrame) draw(lastFrame); });
  observer.observe(wrap);
  document.getElementById("canvas")?.addEventListener("pointerdown", () => view.focus(), { signal: abort.signal });
  document.getElementById("pygame-close")?.addEventListener("click", event => {
    if (!["loading", "running", "paused", "input", "stopping"].includes(window.NetbuchDebugger.state)) {
      view.dispose();
      return;
    }
    event.stopImmediatePropagation();
    void window.NetbuchDebugger.stop().finally(() => view.dispose());
    document.getElementById("pygame-frame").style.display = "none";
  }, { capture: true, signal: abort.signal });
  const view = {
    frame(json) { draw(JSON.parse(json)); },
    caption(text) { document.getElementById("pygame-caption").textContent = String(text); },
    dimensions() {
      const canvas = document.getElementById("canvas");
      const titleHeight = document.getElementById("pygame-titlebar")?.offsetHeight || 0;
      return JSON.stringify({
        width: Math.max(1, Math.floor(wrap.clientWidth || canvas?.width || 640)),
        height: Math.max(1, Math.floor(wrap.clientHeight ? wrap.clientHeight - titleHeight : canvas?.height || 480)),
      });
    },
    resize() { if (lastFrame) draw(lastFrame); },
    focus() {
      if (lastFrame?.layer === "pygame") document.getElementById("canvas")?.focus({ preventScroll: true });
    },
    dispose() {
      removeKeyboardFocus?.();
      observer.disconnect();
      abort.abort();
      if (window.__debugGraphicsView === view) window.__debugGraphicsView = null;
    },
  };
  window.__debugGraphicsView = view;
  return view;
}
