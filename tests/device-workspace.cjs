const assert = require("node:assert/strict");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

async function main() {
  const browser = await chromium.launch({ headless: true,
    ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    page.setDefaultTimeout(90000);
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    const base = process.env.DEBUG_URL || "http://127.0.0.1:8765/";
    async function ready() {
      await page.waitForFunction(() => window.editor?.getValue && window.NetbuchDebugger && window.pyodideReady);
      await page.evaluate(() => window.pyodideReady);
      // The existing boot code refreshes files and the output once more after one second.
      await page.waitForTimeout(1200);
    }
    async function seed() {
      await page.evaluate(() => {
        window.editor.setValue("print('old device')");
        document.getElementById("output").textContent = "old output";
        const FS = window.getFS();
        FS.writeFile("/home/pyodide/upload.py", "x = 1");
        FS.mkdirTree("/home/pyodide/nested");
        FS.writeFile("/home/pyodide/nested/image.png", new Uint8Array([1, 2, 3]));
        localStorage.setItem("file_upload.py", "[1,2,3]");
        localStorage.setItem("calliope.uploadedPyForHex", '{"upload":"x = 1"}');
        localStorage.setItem("user.files.snapshot", "old files");
        window.__uploadedPyForHex = { upload: "x = 1" };
        window.__lastExampleCtx = { baseUrl: "old-example.py", modules: { upload: "x = 1" } };
        sessionStorage.setItem("lastExampleResources", '["old-image.png"]');
        sessionStorage.setItem("netbuch.pendingUrlExampleCode", "old code");
        window.refreshFileList();
      });
    }
    async function select(device) {
      await page.locator("#hamburger-btn").click();
      await page.locator("#device-select").selectOption(device);
      await page.evaluate(() => window.__deviceChangeReady);
      await page.locator("#hamburger-btn").click();
    }
    async function assertEmpty(device) {
      const result = await page.evaluate(() => ({
        code: window.editor.getValue(), output: document.getElementById("output").textContent,
        files: window.getFS().readdir("/home/pyodide").filter(name => name !== "." && name !== ".."),
        uploads: [...window.uploadedFiles], modules: Object.keys(window.__uploadedPyForHex),
        context: window.__lastExampleCtx, saved: Object.keys(localStorage).filter(key => key.startsWith("file_")),
        editorSaved: sessionStorage.getItem("pythonide-editor-content"),
        resources: sessionStorage.getItem("lastExampleResources"),
        pending: sessionStorage.getItem("netbuch.pendingUrlExampleCode"),
        bundled: localStorage.getItem("calliope.uploadedPyForHex"),
        device: document.getElementById("device-select").value,
      }));
      assert.deepEqual(result, {
        code: "", output: "", files: [], uploads: [], modules: [],
        context: { baseUrl: null, modules: {} }, saved: [], editorSaved: null,
        resources: null, pending: null, bundled: null, device,
      });
      assert.match(await page.locator("#files-tbody").innerText(), /leer/);
      assert.equal(await page.locator("#debug-panel").isVisible(), false);
    }

    await page.goto(base, { waitUntil: "domcontentloaded" });
    await ready();
    for (const device of ["c12", "c3", "none"]) {
      await seed();
      await select(device);
      await assertEmpty(device);
    }
    console.log("All device transitions clear editor, output, recursive files and saved uploads: OK");

    await seed();
    await page.evaluate(() => document.getElementById("device-select").dispatchEvent(new Event("change", { bubbles: true })));
    await page.evaluate(() => window.__deviceChangeReady);
    assert.equal(await page.evaluate(() => window.editor.getValue()), "print('old device')");
    await page.evaluate(() => sessionStorage.removeItem("netbuch.pendingUrlExampleCode"));
    await page.reload({ waitUntil: "domcontentloaded" });
    await ready();
    assert.equal(await page.evaluate(() => window.editor.getValue()), "print('old device')", "Restoring the same device must preserve work");
    console.log("Same-device events and normal reload preserve the current workspace: OK");

    await select("c3");
    await page.reload({ waitUntil: "domcontentloaded" });
    await ready();
    assert.equal(await page.evaluate(() => window.editor.getValue()), "");
    assert.equal(await page.evaluate(() => window.getFS().readdir("/home/pyodide").filter(name => name !== "." && name !== "..").length), 0);
    console.log("Deleted code and files do not reappear after reload: OK");

    await select("none");
    await page.evaluate(() => window.editor.setValue("x = 1\nprint(x)\n"));
    await page.locator("#debug-icon").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "paused");
    await select("c12");
    await assertEmpty("c12");
    assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "idle");
    console.log("Changing device stops a paused debugger and clears its inspector: OK");

    await page.evaluate(async () => {
      await window.setDevice("none");
      window.editor.setValue("print('new program')");
    });
    assert.equal(await page.evaluate(() => window.editor.getValue()), "print('new program')");
    await page.evaluate(() => window.postMessage({ type: "UPDATE", payload: { code: "print('transferred')", device: "c3" } }, location.origin));
    await page.waitForFunction(() => window.editor.getValue() === "print('transferred')");
    assert.equal(await page.locator("#device-select").inputValue(), "c3");
    console.log("A program transferred with a new device loads after the workspace reset: OK");
    await select("none");
    await assertEmpty("none");
    await page.evaluate(() => window.editor.setValue(`import pygame
def main():
    pygame.init()
    screen = pygame.display.set_mode((320, 240))
    clock = pygame.time.Clock()
    print('game running')
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
        screen.fill('green')
        pygame.display.flip()
        clock.tick(30)
main()
`));
    await page.locator("#run-icon").click();
    await page.waitForFunction(() => document.getElementById("output").textContent.includes("game running"));
    await select("c3");
    await assertEmpty("c3");
    assert.equal(await page.evaluate(() => window.__pythonRunActive), false);
    console.log("Changing device also stops a running Pygame program: OK");
    assert.deepEqual(errors, []);
    await page.screenshot({ path: "/tmp/netbuch-device-workspace-reset.png" });
    await select("none");
    await page.evaluate(() => window.editor.setValue("print('ready after switch')"));
    await page.locator("#run-icon").click();
    await page.waitForFunction(() => !window.__pythonRunActive && document.getElementById("output").textContent.includes("ready after switch"));
    assert.deepEqual(errors, []);
    console.log("Normal execution remains available after switching back from hardware: OK");
  } finally { await browser.close(); }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
