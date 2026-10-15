const assert = require("node:assert/strict");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH });
  try {
    const page = await browser.newPage({ viewport: { width: 1400, height: 950 } });
    page.setDefaultTimeout(90000);
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765", { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => window.editor && window.NetbuchDebugger);
    await page.evaluate(() => window.pyodideReady);
    await page.evaluate(() => window.getFS().writeFile("/home/pyodide/pygame-debug-input.txt", "asset"));

    async function debug(source) {
      await page.evaluate(code => window.editor.setValue(code), source);
      await page.locator("#debug-icon").click();
      await page.waitForFunction(() => ["paused", "error"].includes(window.NetbuchDebugger.state));
      assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "paused", await page.locator("#debug-status").innerText());
      await page.locator("#debug-continue").click();
      await page.waitForFunction(() => ["finished", "error"].includes(window.NetbuchDebugger.state));
      return { state: await page.evaluate(() => window.NetbuchDebugger.state), status: await page.locator("#debug-status").innerText() };
    }

    const source = "import pygame\nfrom datetime import datetime\nWIDTH = MAXWIDTH\nHEIGHT = MAXHEIGHT\nassert open('pygame-debug-input.txt').read() == 'asset'\nprint(WIDTH, HEIGHT)\nscreen = pygame.display.set_mode((WIDTH, HEIGHT))\nscreen.fill('red')\npygame.display.flip()\nwith open('pygame-debug-output.txt', 'w') as f:\n    f.write('result')\npygame.quit()\n";
    let result = await debug("import pygame\nWIDTH = MAXWIDTH\nHEIGHT = MAXHEIGHT\nprint(WIDTH, HEIGHT)\n");
    assert.equal(result.state, "finished", result.status);
    await page.locator("#debug-close").click();
    console.log("Pygame dimensions without creating a display: OK");
    result = await debug("import pygame\nfrom datetime import datetime\nWIDTH = MAXWIDTH\nHEIGHT = MAXHEIGHT\nprint(WIDTH, HEIGHT)\n");
    assert.equal(result.state, "finished", result.status);
    await page.locator("#debug-close").click();
    console.log("Pygame dimensions with datetime and without creating a display: OK");
    result = await debug(source);
    assert.equal(result.state, "finished", result.status + "\n" + await page.locator("#output").innerText());
    const dimensions = (await page.locator("#output").innerText()).trim().match(/(\d+) (\d+)$/);
    assert.ok(dimensions, "MAXWIDTH and MAXHEIGHT must be positive integer canvas dimensions");
    assert.ok(Number(dimensions[1]) > 0 && Number(dimensions[2]) > 0);
    assert.equal(await page.evaluate(() => window.NetbuchDebugger.runtimeVersion), "314.0.7");
    assert.equal(await page.evaluate(() => window.getFS().readFile("/home/pyodide/pygame-debug-output.txt", {encoding:"utf8"})), "result");
    await page.locator("#debug-close").click();
    console.log("Pygame IDE dimensions in a fresh runtime: OK");

    result = await debug("import pygame\nWIDTH = UNKNOWN_DIMENSION\n");
    assert.equal(result.state, "error");
    assert.match(result.status, /NameError.*UNKNOWN_DIMENSION.*Zeile 2/);
    assert.doesNotMatch(result.status, /out of bounds|memory access/i);
    await page.locator("#debug-close").click();
    console.log("A missing name reports a Python error rather than a memory trap: OK");

    result = await debug(source);
    assert.equal(result.state, "finished", result.status);
    await page.locator("#debug-close").click();
    console.log("Pygame execution recovers after an error: OK");
    await page.evaluate(() => window.editor.setValue("print('normal after pygame')\n"));
    await page.locator("#run-icon").click();
    await page.waitForFunction(() => document.getElementById("output").textContent.includes("normal after pygame"));
    assert.equal(await page.evaluate(() => window.__mainPy.version), "0.29.0");
    console.log("Normal execution keeps its original runtime: OK");
    await page.evaluate(() => window.editor.setValue("import pygame\nscreen = pygame.display.set_mode((200, 120))\nscreen.fill('blue')\npygame.display.flip()\npygame.quit()\nprint('normal pygame done')\n"));
    await page.locator("#run-icon").click();
    await page.waitForFunction(() => !window.__pythonRunActive && document.getElementById("output").textContent.includes("normal pygame done"));
    result = await debug(source);
    assert.equal(result.state, "finished", result.status);
    await page.locator("#debug-close").click();
    console.log("Normal Pygame execution and returning to the debugger: OK");
    assert.deepEqual(errors, []);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
