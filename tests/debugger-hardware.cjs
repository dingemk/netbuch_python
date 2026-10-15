const assert = require("node:assert/strict");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

async function main() {
  const browser = await chromium.launch({ headless: true,
    ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}) });
  try {
    const page = await browser.newPage({ viewport: { width: 1200, height: 800 } });
    page.setDefaultTimeout(90000);
    page.on("pageerror", error => console.error("PAGE:", error.message));
    page.on("requestfailed", request => console.error("REQUEST:", request.url(), request.failure()?.errorText));
    await page.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765", { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => window.NetbuchDebugger);
    const debug = page.locator("#debug-icon");
    assert.equal(await debug.isVisible(), true);
    for (const device of ["c12", "none", "c3", "none", "c3"]) {
      await page.locator("#hamburger-btn").click();
      await page.locator("#device-select").selectOption(device);
      assert.equal(await debug.isVisible(), device === "none");
      assert.equal(await page.locator("#run-icon").isVisible(), device === "none");
      assert.equal(await page.locator("#device-select").inputValue(), device);
      await page.locator("#hamburger-btn").click();
    }
    await page.screenshot({ path: "/tmp/netbuch-hardware-debug-hidden.png", clip: { x: 0, y: 0, width: 1200, height: 100 } });
    await page.reload({ waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => window.NetbuchDebugger);
    assert.equal(await page.locator("#device-select").inputValue(), "c3");
    assert.equal(await debug.isVisible(), false);
    await page.locator("#hamburger-btn").click();
    await page.locator("#device-select").selectOption("none");
    assert.equal(await debug.isVisible(), true);
    await page.locator("#hamburger-btn").click();
    await page.screenshot({ path: "/tmp/netbuch-hardware-debug-visible.png", clip: { x: 0, y: 0, width: 1200, height: 100 } });
    console.log("Debugger hidden for both hardware options, restored on reload and visible without hardware: OK");
  } finally { await browser.close(); }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
