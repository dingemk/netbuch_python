const assert = require("node:assert/strict");
const { chromium, webkit } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

async function check(engine, ipad) {
  const browser = await engine.launch({ headless: true,
    ...(ipad ? {} : { executablePath: process.env.CHROME_PATH }) });
  try {
    const page = await browser.newPage({ viewport: { width: ipad ? 820 : 1400, height: ipad ? 1180 : 950 },
      ...(ipad ? { hasTouch: true, userAgent: "Mozilla/5.0 (iPad; CPU OS 27_0_1 like Mac OS X) AppleWebKit/605.1.15 Version/27.0 Mobile/15E148 Safari/605.1.15" } : {}) });
    page.setDefaultTimeout(120000);
    const errors = [];
    page.on("pageerror", error => { errors.push(error.message); console.error("PAGE:", error.message); });
    page.on("requestfailed", request => console.error("REQUEST:", request.url(), request.failure()?.errorText));
    await page.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765", { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => typeof window.editor?.setValue === "function" && window.NetbuchDebugger);
    await page.evaluate(() => window.pyodideReady);
    console.log((ipad ? "iPad" : "Desktop") + " datetime test runtime ready");

    for (const pygame of (ipad ? [false] : [false, true])) {
      const source = (pygame ? "import pygame\n" : "") +
        "from datetime import datetime\nnow = datetime(2026, 1, 27, 13, 45, 6)\n" +
        "time_str = now.strftime('%H:%M:%S')\ndate_str = now.strftime('%d.%m.%Y')\n" +
        "def format_time(value):\n    return value.strftime('%H:%M:%S')\n" +
        "print(time_str, date_str, format_time(now))\n";
      await page.evaluate(code => window.editor.setValue(code), source);
      await page.locator("#debug-icon").click();
      const target = pygame ? 6 : 5;
      for (let line = 1; line <= target; line++) {
        await page.waitForFunction(() => ["paused", "error"].includes(window.NetbuchDebugger.state));
        assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "paused", await page.locator("#debug-status").innerText());
        assert.match(await page.locator("#debug-status").innerText(), new RegExp("Zeile " + line + "$"));
        if (line < target) await page.locator("#debug-over").click();
      }
      assert.match(await page.locator("#debug-variables-body").innerText(), /time_str\s+str\s+'13:45:06'/);
      assert.match(await page.locator("#debug-variables-body").innerText(), /date_str\s+str\s+'27\.01\.2026'/);
      await page.screenshot({ path: `/tmp/netbuch-datetime-${ipad ? "ipad" : pygame ? "pygame" : "desktop"}.png` });
      await page.locator("#debug-continue").click();
      await page.waitForFunction(() => ["finished", "error"].includes(window.NetbuchDebugger.state));
      assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "finished", await page.locator("#debug-status").innerText());
      assert.match(await page.locator("#output").innerText(), /13:45:06 27\.01\.2026 13:45:06/);
      await page.locator("#debug-close").click();
      await page.locator("#debug-panel").waitFor({ state: "hidden" });
      console.log((ipad ? "iPad" : pygame ? "Pygame" : "Desktop") + " datetime.strftime stepping, variables and function calls: OK");
    }
    assert.deepEqual(errors, []);
  } finally { await browser.close(); }
}

(async () => { await check(chromium, false); await check(webkit, true); })().catch(error => {
  console.error(error); process.exitCode = 1;
});
