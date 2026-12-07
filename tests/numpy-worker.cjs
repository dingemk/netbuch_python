const assert = require("node:assert/strict");
const { chromium, webkit } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

async function main() {
  const safari = process.env.KEYBOARD_ENGINE === "webkit";
  const ipad = process.env.NUMPY_DEBUG === "ipad";
  const browser = await (safari ? webkit : chromium).launch({ headless: true,
    ...(!safari && process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 },
      ...(ipad ? { hasTouch: true, userAgent: "Mozilla/5.0 (iPad; CPU OS 27_0 like Mac OS X) AppleWebKit/605.1.15 Version/27.0 Mobile/15E148 Safari/605.1.15" } : {}) });
    page.setDefaultTimeout(90000);
    page.on("pageerror", error => console.error("PAGE:", error.message));
    page.on("requestfailed", request => console.error("REQUEST:", request.url(), request.failure()?.errorText));
    page.on("console", message => { if (message.type() === "error") console.error("CONSOLE:", message.text()); });
    await page.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765/", { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => window.editor?.setValue && window.pyodideReady);
    await page.evaluate(() => window.pyodideReady);
    console.log("Worker ready");
    assert.equal(await page.evaluate(() => window.pyBackend.kind), "worker");
    if (ipad) {
      await page.evaluate(() => window.editor.setValue("import numpy as np\nprint(np.array([100, 2000]))\n"));
      await page.locator("#debug-icon").click();
      await page.waitForFunction(() => ["paused", "error"].includes(window.NetbuchDebugger.state));
      assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "paused", await page.locator("#debug-status").innerText());
      await page.locator("#debug-continue").click();
      await page.waitForFunction(() => ["finished", "error"].includes(window.NetbuchDebugger.state));
      assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "finished", await page.locator("#debug-status").innerText());
      assert.match(await page.locator("#output").innerText(), /\[\s*100\s+2000\s*\]/);
      await page.locator("#debug-close").click();
      console.log("iPad debugger: NumPy array: OK");
    }

    async function run(source, expected, backend = "worker") {
      console.log("Running:", source.split("\n")[0]);
      await page.evaluate(code => window.editor.setValue(code), source);
      await page.locator("#run-icon").click();
      await page.waitForFunction(() => !window.__pythonRunActive && document.getElementById("output").textContent.trim());
      const output = await page.locator("#output").textContent();
      assert.match(output, expected);
      assert.equal(await page.evaluate(() => window.pyBackend.kind), backend);
    }
    await page.evaluate(() => window.pyWorkerClient.run("numpy_worker_sentinel = 42"));
    await run("import numpy as np\np = np.array([100,2000])\nprint(p)\n", /\[\s*100\s+2000\s*\]/);
    assert.equal(await page.evaluate(() => window.pyWorkerClient.run("numpy_worker_sentinel")), 42,
      "Loading imports must not replace the running Python interpreter");
    await run("import math, numpy as np\nprint(np.array([math.isqrt(100), 2000]))\n", /\[\s*10\s+2000\s*\]/);
    await run("from numpy import array\nprint(array([3, 4]))\n", /\[3 4\]/);
    await run("import math\nprint(math.isqrt(81))\n", /^9$/m);
    await run("import nonexistent_numpy_test_package\n", /Modul nicht gefunden|ModuleNotFoundError/);
    await run("import numpy as np\nprint(np.array([100, 2000]))\n", /\[\s*100\s+2000\s*\]/);
    await page.screenshot({ path: `/tmp/netbuch-numpy-${safari ? "webkit" : "chrome"}.png` });
    console.log("Worker: NumPy, mixed/stdlib imports, repeated runs and interpreter identity: OK");
    await page.evaluate(() => {
      window.getFS().writeFile("/home/pyodide/numpy-test-input.txt", "test");
      window.refreshFileList();
    });
    await run("import numpy as np\nprint(np.array([100, 2000]))\n", /\[\s*100\s+2000\s*\]/, "main");
    console.log("Main runtime with uploaded files: NumPy array: OK");
  } finally { await browser.close(); }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
