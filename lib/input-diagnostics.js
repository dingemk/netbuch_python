(() => {
  if (new URLSearchParams(location.search).get("keyboardDiagnostics") !== "1") return;

  const panel = document.createElement("section");
  panel.setAttribute("aria-label", "Tastaturdiagnose");
  Object.assign(panel.style, {
    position: "fixed", bottom: "12px", right: "12px", zIndex: "10000",
    width: "min(640px, calc(100vw - 24px))", maxHeight: "35vh", overflow: "auto",
    background: "#fff", color: "#171717", border: "2px solid #168579",
    padding: "10px", font: "13px monospace", boxShadow: "0 2px 8px #0003",
  });
  const heading = document.createElement("strong");
  const log = document.createElement("pre");
  log.style.margin = "8px 0 0";
  log.style.whiteSpace = "pre-wrap";
  log.style.overflowWrap = "anywhere";
  panel.append(heading, log);
  document.body.append(panel);

  let domCount = 0;
  let pygameCount = 0;
  let pendingFrame = null;
  const entries = [];
  const name = element => element?.id || element?.tagName?.toLowerCase() || "-";
  function render(entry) {
    if (entry) entries.push(entry);
    if (entries.length > 8) entries.shift();
    if (pendingFrame !== null) return;
    pendingFrame = requestAnimationFrame(() => {
      pendingFrame = null;
      heading.textContent = `Tastaturdiagnose | Browser: ${domCount} | Pygame: ${pygameCount}`;
      log.textContent = entries.join("\n");
    });
  }
  for (const type of ["keydown", "keyup"]) {
    window.addEventListener(type, event => {
      // Only record game controls, never typed text or editor contents.
      if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Escape"].includes(event.key)) return;
      domCount++;
      render(`DOM ${event.type} ${event.key} code=${event.code} keyCode=${event.keyCode} location=${event.location}` +
        ` Ziel=${name(event.target)} Fokus=${name(document.activeElement)} verhindert=${event.defaultPrevented}`);
    }, true);
  }
  window.NetbuchInputDiagnostics = {
    pygame(json) {
      for (const event of JSON.parse(json)) {
        if (event.key == null) continue;
        pygameCount++;
        render(`Pygame type=${event.type} key=${event.key}`);
      }
    },
  };
  window.addEventListener("netbuch:program-start", () => {
    domCount = 0;
    pygameCount = 0;
    entries.length = 0;
    render("Programm gestartet");
  });
  render("Bereit");
})();
