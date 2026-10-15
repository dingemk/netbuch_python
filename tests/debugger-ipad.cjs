const assert = require("node:assert/strict");
const { webkit } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

async function main() {
  const browser = await webkit.launch({ headless: true });
  try {
    const page = await browser.newPage({
      viewport: { width: 820, height: 1180 }, hasTouch: true,
      userAgent: "Mozilla/5.0 (iPad; CPU OS 27_0_1 like Mac OS X) AppleWebKit/605.1.15 Version/27.0 Mobile/15E148 Safari/605.1.15",
    });
    page.setDefaultTimeout(90000);
    await page.addInitScript(() => {
      delete WebAssembly.Suspending;
      delete WebAssembly.promising;
    });
    page.on("pageerror", error => console.error("WEBKIT PAGE:", error.message));
    await page.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765", { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => window.editor && window.NetbuchDebugger);
    await page.evaluate(() => window.pyodideReady);
    assert.equal(await page.evaluate(() => window.editor.__kind), "codemirror6");
    console.log("WebKit ready; JSPI:", await page.evaluate(() => typeof WebAssembly.Suspending));

    async function start(source) {
      await page.evaluate(code => window.editor.setValue(code), source);
      await page.locator("#debug-icon").tap();
      await page.waitForFunction(() => ["paused", "error"].includes(window.NetbuchDebugger.state));
      assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "paused", await page.locator("#debug-status").innerText());
      assert.equal(await page.evaluate(() => window.NetbuchDebugger.backend), "worker");
    }
    async function close() {
      await page.locator("#debug-close").tap();
      await page.locator("#debug-panel").waitFor({ state: "hidden" });
    }

    await start("x = 5\ny = 10\nz = x + y\nprint(z)\n");
    await page.locator("#debug-over").tap();
    await page.waitForFunction(() => document.getElementById("debug-status").textContent.includes("Zeile 2"));
    assert.match(await page.locator("#debug-variables-body").innerText(), /x\s+int\s+5/);
    await page.locator("#debug-continue").tap();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "finished");
    assert.equal((await page.locator("#output").innerText()).trim(), "15");
    await close();
    console.log("WebKit stepping and variables: OK");

    await start("class Counter:\n    def __init__(self, value):\n        self.value = value\n    def get(self):\n        return self.value\nc = Counter(7)\nprint(c.get())\n");
    for (const line of [1, 2, 4, 6, 3]) {
      await page.locator("#debug-into").tap();
      await page.waitForFunction(number => document.getElementById("debug-status").textContent.includes("Zeile " + number), line);
    }
    await page.locator("#debug-continue").tap();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "finished");
    assert.equal((await page.locator("#output").innerText()).trim(), "7");
    await close();
    console.log("WebKit classes and constructors: OK");

    await page.evaluate(() => window.editor.setValue("from turtle import *\nforward(80)\nright(90)\nforward(60)\n"));
    await page.locator(".cm-lineNumbers .cm-gutterElement").filter({ hasText: /^3$/ }).tap();
    await page.locator("#debug-icon").tap();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "paused");
    await page.locator("#debug-continue").tap();
    await page.waitForFunction(() => document.getElementById("debug-status").textContent.includes("Zeile 3"));
    assert.equal(await page.evaluate(() => window.ycor()), 80);
    assert.equal(await page.evaluate(() => window.heading()), 0);
    const darkPixels = await page.evaluate(() => {
      const canvas = document.getElementById("turtleCanvas");
      const data = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
      let dark = 0;
      for (let i = 0; i < data.length; i += 4) if (data[i + 3] && data[i] < 230 && data[i + 1] < 230 && data[i + 2] < 230) dark++;
      return dark;
    });
    await page.screenshot({ path: "/tmp/netbuch-debugger-webkit.png" });
    assert.ok(darkPixels > 50, "Turtle strokes must render, including antialiased pixels");
    await close();
    console.log("WebKit touch breakpoints and Turtle pixels: OK");

    await start("name = input('Name: ')\nprint(name)\n");
    await page.locator("#debug-continue").tap();
    await page.locator("#debug-input").fill("Ada");
    await page.locator("#debug-input-form button").tap();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "finished");
    assert.match(await page.locator("#output").innerText(), /Ada/);
    await close();
    console.log("WebKit interactive input: OK");

    await start("n = 0\nwhile True:\n    n += 1\n");
    await page.locator("#debug-continue").tap();
    await page.locator("#debug-stop").tap();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "stopped");
    await close();
    console.log("WebKit infinite loop interruption: OK");

    await page.evaluate(() => {
      const fs = window.getFS();
      fs.writeFile("/home/pyodide/debug_input.txt", "before");
    });
    await start("with open('debug_input.txt') as f:\n    text = f.read()\nprint(text)\nwith open('debug_output.txt', 'w') as f:\n    f.write('result')\n");
    await page.locator("#debug-continue").tap();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "finished");
    assert.match(await page.locator("#output").innerText(), /before/);
    assert.equal(await page.evaluate(() => window.getFS().readFile("/home/pyodide/debug_output.txt", { encoding: "utf8" })), "result");
    await close();
    console.log("WebKit uploaded files and generated files: OK");

    await start("with open('debug_input.txt', 'w') as f:\n    f.write('debugger')\n");
    await page.locator("#debug-over").tap();
    await page.waitForFunction(() => document.getElementById("debug-status").textContent.includes("Zeile 2"));
    await page.evaluate(() => window.getFS().writeFile("/home/pyodide/debug_input.txt", "upload"));
    await page.locator("#debug-continue").tap();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "finished");
    assert.equal(await page.evaluate(() => window.getFS().readFile("/home/pyodide/debug_input.txt", { encoding: "utf8" })), "upload");
    await close();
    console.log("WebKit uploads changed during pause are preserved: OK");

    await page.evaluate(() => window.editor.setValue("print('Normalbetrieb')\n"));
    await page.locator("#run-icon").tap();
    await page.waitForFunction(() => document.getElementById("output").textContent.includes("Normalbetrieb"));
    console.log("WebKit normal execution after debugging: OK");
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
