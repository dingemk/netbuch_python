const assert = require("node:assert/strict");
const { webkit } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const prefix = "import numpy as np\nfrom jturtle import *\nspeed(0)\nhideturtle()\n";

async function check(browser, ipad) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 },
    ...(ipad ? { hasTouch: true, userAgent: "Mozilla/5.0 (iPad; CPU OS 27_0 like Mac OS X) AppleWebKit/605.1.15 Version/27.0 Mobile/15E148 Safari/605.1.15" } : {}) });
  try {
    page.setDefaultTimeout(90000);
    await page.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765/", { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => window.editor?.setValue && window.pyodideReady && window.NetbuchDebugger);
    await page.evaluate(() => window.pyodideReady);
    await page.evaluate(() => {
      localStorage.setItem("ui.canvasH", "550");
      window.__setLayoutPreservingResizers("canvas-output");
    });
    await page.waitForFunction(() => Math.round(document.getElementById("canvas-wrap").getBoundingClientRect().height) === 550);

    async function run(body, failure = false) {
      await page.evaluate(source => window.editor.setValue(source), prefix + body);
      await page.locator("#run-icon").click();
      await page.waitForFunction(() => !window.__pythonRunActive && document.getElementById("output").textContent.trim());
      if (failure) {
        assert.match(await page.locator("#output .fe-what").innerText(), /Turtle-Koordinaten: goto\(\) erwartet/,
          await page.locator("#output .fe-raw").textContent());
        assert.deepEqual(await page.evaluate(() => [window.xcor(), window.ycor()]), [30, 40]);
      } else {
        assert.match(await page.locator("#output").innerText(), /done/);
        assert.equal(await page.locator("#output .fe-card").count(), 0);
        assert.deepEqual(await page.evaluate(() => [window.xcor(), window.ycor()]), [100, 200]);
      }
    }
    await run("s = np.array([100, 200])\nprint(s)\nprint(*s)\ngoto(*s)\nprint('done')\n");
    console.log("Unpacked coordinates: OK");
    const expanded = await page.locator("#turtleCanvas").evaluate(canvas => canvas.toDataURL());
    await run("s = np.array([100, 200])\nprint(s)\nprint(*s)\ngoto(s)\nprint('done')\n");
    assert.ok(await page.locator("#turtleCanvas").evaluate(canvas => canvas.toDataURL()) === expanded,
      "goto(array) must draw exactly the same line as goto(*array)");
    for (const expression of ["[100, 200]", "(100, 200)", "np.array([100, 200], dtype=np.float64)",
      "np.array([100, 0, 200, 0])[::2]"]) {
      await run(`goto(${expression})\nprint('done')\n`);
    }
    await run("setpos(np.array([100, 200]))\nprint('done')\n");
    await run("setposition(np.array([100, 200]))\nprint('done')\n");
    for (const expression of ["np.array([100])", "np.array([100, 200, 300])", "np.array([[100], [200]])",
      "np.array([np.nan, 200])", "np.array([100, np.inf])", "'invalid'"]) {
      await run(`goto(30, 40)\ngoto(${expression})\nprint('must not run')\n`, true);
      assert.doesNotMatch(await page.locator("#output").innerText(), /must not run/);
    }
    await run("goto(np.array([100, 200]))\nprint('done')\n");
    console.log(`${ipad ? "iPad" : "Desktop"} normal run: NumPy pairs, lists/tuples, aliases, validation, recovery and identical drawing: OK`);

    if (ipad) {
      await page.evaluate(source => window.editor.setValue(source), prefix + "goto(np.array([100, 200]))\nprint('debug done')\n");
      await page.locator("#debug-icon").click();
      await page.waitForFunction(() => ["paused", "error"].includes(window.NetbuchDebugger.state));
      assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "paused", await page.locator("#debug-status").innerText());
      await page.locator("#debug-continue").click();
      await page.waitForFunction(() => ["finished", "error"].includes(window.NetbuchDebugger.state));
      assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "finished", await page.locator("#debug-status").innerText());
      assert.deepEqual(await page.evaluate(() => [window.xcor(), window.ycor()]), [100, 200]);
      console.log("iPad debugger: NumPy coordinate pair reaches Turtle through the worker bridge: OK");
    }
    await page.screenshot({ path: `/tmp/netbuch-numpy-turtle-${ipad ? "ipad" : "desktop"}.png` });
  } finally { await page.close(); }
}
async function main() {
  const browser = await webkit.launch({ headless: true });
  try { await check(browser, false); await check(browser, true); }
  finally { await browser.close(); }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
