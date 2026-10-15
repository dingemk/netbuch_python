const assert = require("node:assert/strict");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

async function main() {
  const browser = await chromium.launch({
    headless: true,
    ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}),
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1366, height: 900 } });
    page.setDefaultTimeout(60000);
    page.on("pageerror", error => console.error("PAGE:", error.message));
    page.on("requestfailed", request => console.error("REQUEST:", request.url(), request.failure()?.errorText));
    await page.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765", { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => window.editor && window.preparePythonDebugger && window.NetbuchDebugger);
    await page.evaluate(() => window.pyodideReady);
    console.log("Python ready; JSPI:", await page.evaluate(() => typeof WebAssembly.Suspending));
    await page.evaluate(() => window.editor.setValue("x = 5\ny = 10\nz = x + y\nprint(z)\n"));
    await page.locator("#debug-icon").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "paused" || window.NetbuchDebugger.state === "error");
    assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "paused", await page.locator("#debug-status").innerText());
    assert.match(await page.locator("#debug-status").innerText(), /Zeile 1/);
    await page.locator("#debug-over").click();
    await page.waitForFunction(() => document.getElementById("debug-status").textContent.includes("Zeile 2"));
    assert.match(await page.locator("#debug-variables-body").innerText(), /x\s+int\s+5/);
    await page.screenshot({ path: "/tmp/netbuch-debugger-desktop.png" });
    await page.locator("#debug-continue").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "finished");
    assert.equal((await page.locator("#output").innerText()).trim(), "15");
    console.log("Assignments and actual pause: OK");

    await page.evaluate(() => window.editor.setValue("total = 0\nfor i in range(3):\n    total += i\nprint(total)\n"));
    await page.locator(".monaco-editor .line-numbers").filter({ hasText: /^3$/ }).click();
    await page.locator("#debug-start").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "paused");
    await page.locator("#debug-continue").click();
    await page.waitForFunction(() => document.getElementById("debug-status").textContent.includes("Zeile 3"));
    assert.match(await page.locator("#debug-variables-body").innerText(), /i\s+int\s+0/);
    await page.locator("#debug-continue").click();
    await page.waitForFunction(() => document.getElementById("debug-variables-body").textContent.includes("iint1"));
    await page.locator("#debug-stop").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "stopped");
    console.log("Clickable Monaco breakpoints: OK");

    await page.evaluate(() => window.editor.setValue("from turtle import *\nspeed(0)\nforward(80)\nright(90)\nforward(60)\n"));
    await page.locator("#debug-start").click();
    await page.waitForFunction(() => document.getElementById("debug-status").textContent.includes("Zeile 1"));
    for (const line of [2, 3, 4]) {
      await page.locator("#debug-over").click();
      await page.waitForFunction(number => document.getElementById("debug-status").textContent.includes("Zeile " + number), line);
    }
    assert.ok(Math.abs(await page.evaluate(() => window.xcor())) < 0.001);
    assert.equal(await page.evaluate(() => window.ycor()), 80);
    assert.equal(await page.evaluate(() => window.heading()), 0);
    const canvasPixels = await page.evaluate(() => {
      const canvas = document.getElementById("turtleCanvas");
      const data = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
      let dark = 0;
      for (let i = 0; i < data.length; i += 4) if (data[i + 3] && data[i] < 100 && data[i + 1] < 100 && data[i + 2] < 100) dark++;
      return dark;
    });
    assert.ok(canvasPixels > 50, "Turtle line must render");
    await page.screenshot({ path: "/tmp/netbuch-debugger-turtle.png" });
    await page.locator("#debug-stop").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "stopped");
    assert.equal(await page.evaluate(() => window.ycor()), 80);
    console.log("Turtle canvas and Stop: OK");

    await page.evaluate(() => window.editor.setValue("n = 0\nwhile True:\n    n += 1\n"));
    await page.locator("#debug-start").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "paused");
    await page.locator("#debug-continue").click();
    await page.locator("#debug-stop").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "stopped");
    assert.equal(await page.evaluate(() => (window.__mainPy || window.pyodide).runPython("__import__('sys').gettrace() is None")), true);
    console.log("Infinite Python loop remains stoppable: OK");

    await page.evaluate(() => window.editor.setValue("name = input('Name: ')\nprint(name)\n"));
    await page.locator("#debug-start").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "paused");
    await page.locator("#debug-continue").click();
    await page.locator("#debug-input").fill("Ada");
    await page.locator("#debug-input-form button").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "finished");
    assert.match(await page.locator("#output").innerText(), /Ada/);
    console.log("Interactive input: OK");

    await page.locator("#debug-close").click();
    await page.evaluate(() => window.editor.setValue("print('Normalbetrieb')\n"));
    await page.locator("#run-icon").click();
    await page.waitForFunction(() => document.getElementById("output").textContent.includes("Normalbetrieb"));
    console.log("Normal execution after debugging: OK");

    await page.evaluate(() => window.editor.setValue("x = 5\ny = x + 1\n"));
    await page.setViewportSize({ width: 390, height: 844 });
    await page.locator("#debug-icon").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "paused");
    await page.screenshot({ path: "/tmp/netbuch-debugger-mobile.png" });
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    assert.equal(overflow, false, "Mobile UI must not overflow horizontally");
    await page.locator("#debug-close").click();
    console.log("Mobile layout: OK");

    const ipad = await browser.newPage({
      viewport: { width: 820, height: 1180 }, hasTouch: true,
    });
    ipad.on("pageerror", error => console.error("IPAD PAGE:", error.stack));
    const cmUrl = new URL(process.env.DEBUG_URL || "http://127.0.0.1:8765");
    cmUrl.searchParams.set("editor", "codemirror6");
    await ipad.goto(cmUrl.href, { waitUntil: "domcontentloaded" });
    await ipad.waitForFunction(() => window.editor && window.NetbuchDebugger);
    await ipad.evaluate(() => window.pyodideReady);
    assert.equal(await ipad.evaluate(() => window.editor.__kind), "codemirror6");
    await ipad.evaluate(() => window.editor.setValue("x = 1\nx += 1\nprint(x)\n"));
    await ipad.locator("#debug-icon").click();
    await ipad.waitForFunction(() => window.NetbuchDebugger.state === "paused" || window.NetbuchDebugger.state === "error");
    assert.equal(await ipad.evaluate(() => window.NetbuchDebugger.state), "paused", await ipad.locator("#debug-status").innerText());
    assert.equal(await ipad.locator(".debug-current-line").count(), 1, "First CodeMirror line must highlight");
    assert.equal(await ipad.locator(".cm-content").getAttribute("contenteditable"), "false");
    await ipad.locator(".cm-lineNumbers .cm-gutterElement").filter({ hasText: /^2$/ }).click();
    await ipad.locator("#debug-continue").click();
    await ipad.waitForFunction(() => document.getElementById("debug-status").textContent.includes("Zeile 2"))
      .catch(async error => {
        console.error(await ipad.evaluate(() => ({ state: window.NetbuchDebugger.state, status: document.getElementById("debug-status").textContent, output: document.getElementById("output").textContent })));
        await ipad.screenshot({ path: "/tmp/netbuch-debugger-codemirror-failure.png" });
        throw error;
      });
    await ipad.screenshot({ path: "/tmp/netbuch-debugger-codemirror.png" });
    await ipad.locator("#debug-close").click();
    await ipad.locator("#debug-panel").waitFor({ state: "hidden" });
    assert.equal(await ipad.locator(".cm-content").getAttribute("contenteditable"), "true");
    console.log("CodeMirror highlighting, breakpoints and read-only state: OK");
    await ipad.close();

    const ios = await browser.newPage({
      viewport: { width: 820, height: 1180 }, hasTouch: true,
      userAgent: "Mozilla/5.0 (iPad; CPU OS 27_0_1 like Mac OS X) AppleWebKit/605.1.15 Version/27.0 Mobile/15E148 Safari/605.1.15",
    });
    ios.setDefaultTimeout(120000);
    await ios.addInitScript(() => {
      delete WebAssembly.Suspending;
      delete WebAssembly.promising;
    });
    ios.on("pageerror", error => console.error("IOS PAGE:", error.stack));
    await ios.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765", { waitUntil: "domcontentloaded" });
    await ios.waitForFunction(() => window.editor && window.NetbuchDebugger);
    await ios.evaluate(() => window.pyodideReady);
    await ios.evaluate(() => window.editor.setValue("def add(a, b):\n    total = a + b\n    return total\nx = add(2, 3)\nprint(x)\n"));
    await ios.locator("#debug-icon").tap();
    await ios.waitForFunction(() => ["paused", "error"].includes(window.NetbuchDebugger.state));
    assert.equal(await ios.evaluate(() => window.NetbuchDebugger.state), "paused", await ios.locator("#debug-status").innerText());
    assert.equal(await ios.evaluate(() => window.NetbuchDebugger.runtimeVersion), "0.29.0");
    assert.equal(await ios.evaluate(() => window.NetbuchDebugger.backend), "worker");
    await ios.locator("#debug-over").tap();
    await ios.waitForFunction(() => document.getElementById("debug-status").textContent.includes("Zeile 4"));
    await ios.locator("#debug-into").tap();
    await ios.waitForFunction(() => document.getElementById("debug-status").textContent.includes("Zeile 2"));
    assert.match(await ios.locator("#debug-variables-body").innerText(), /a\s+int\s+2/);
    await ios.locator("#debug-out").tap();
    await ios.waitForFunction(() => document.getElementById("debug-status").textContent.includes("Zeile 5"));
    await ios.locator("#debug-continue").tap();
    await ios.waitForFunction(() => window.NetbuchDebugger.state === "finished");
    assert.equal((await ios.locator("#output").innerText()).trim(), "5");
    console.log("iOS runtime and Step Over/Into/Out: OK");

    await ios.evaluate(() => window.editor.setValue("from turtle import *\nforward(80)\nright(90)\nforward(60)\n"));
    await ios.locator(".cm-lineNumbers .cm-gutterElement").filter({ hasText: /^3$/ }).tap();
    await ios.locator("#debug-start").tap();
    await ios.waitForFunction(() => window.NetbuchDebugger.state === "paused");
    await ios.locator("#debug-continue").tap();
    await ios.waitForFunction(() => document.getElementById("debug-status").textContent.includes("Zeile 3"));
    assert.equal(await ios.evaluate(() => window.ycor()), 80);
    assert.equal(await ios.evaluate(() => window.heading()), 0);
    await ios.screenshot({ path: "/tmp/netbuch-debugger-ipad.png" });
    await ios.locator("#debug-close").tap();
    await ios.locator("#debug-panel").waitFor({ state: "hidden" });
    await ios.evaluate(() => window.editor.setValue("print('Normalbetrieb')\n"));
    await ios.locator("#run-icon").tap();
    await ios.waitForFunction(() => document.getElementById("output").textContent.includes("Normalbetrieb"));
    await ios.close();
    console.log("iOS touch breakpoints, Turtle and normal execution: OK");

    const unsupported = await browser.newPage({
      viewport: { width: 820, height: 1180 }, hasTouch: true,
      userAgent: "Mozilla/5.0 (iPad; CPU OS 26_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148",
    });
    await unsupported.addInitScript(() => {
      delete WebAssembly.Suspending;
      delete WebAssembly.promising;
      Object.defineProperty(window, "isSecureContext", { value: false });
    });
    await unsupported.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765", { waitUntil: "domcontentloaded" });
    await unsupported.waitForFunction(() => window.editor && window.NetbuchDebugger);
    await unsupported.evaluate(() => window.pyodideReady);
    await unsupported.evaluate(() => window.editor.setValue("print('Normalbetrieb')\n"));
    await unsupported.locator("#debug-icon").click();
    await unsupported.waitForFunction(() => window.NetbuchDebugger.state === "error");
    assert.match(await unsupported.locator("#debug-status").innerText(), /HTTPS/);
    await unsupported.locator("#debug-close").click();
    await unsupported.locator("#run-icon").click();
    await unsupported.waitForFunction(() => document.getElementById("output").textContent.includes("Normalbetrieb"));
    await unsupported.close();
    console.log("Unsupported runtime fails cleanly; normal execution still works: OK");
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
