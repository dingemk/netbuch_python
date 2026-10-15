const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

async function main() {
  const browser = await chromium.launch({
    headless: true,
    ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}),
  });
  const base = process.env.DEBUG_URL || "http://127.0.0.1:8765";
  try {
    const page = await browser.newPage({ viewport: { width: 1200, height: 800 } });
    page.setDefaultTimeout(90000);
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));

    if (process.env.UPDATE_HELP_SCREENSHOT === "1") {
      await page.goto(base, { waitUntil: "domcontentloaded" });
      await page.waitForFunction(() => typeof window.editor?.setValue === "function" && window.NetbuchDebugger);
      await page.evaluate(() => window.pyodideReady);
      await page.evaluate(() => window.editor.setValue("x = 5\ny = 10\nz = x + y\nprint(z)\n"));
      await page.locator("#debug-icon").click();
      for (const line of [1, 2, 3]) {
        await page.waitForFunction(number => window.NetbuchDebugger.state === "paused" &&
          document.getElementById("debug-status").textContent.endsWith("Zeile " + number), line);
        if (line < 3) await page.locator("#debug-over").click();
      }
      assert.match(await page.locator("#debug-variables-body").innerText(), /x\s+int\s+5/);
      assert.match(await page.locator("#debug-variables-body").innerText(), /y\s+int\s+10/);
      await page.screenshot({ path: path.join(__dirname, "../help/debugger.png"),
        clip: { x: 0, y: 0, width: 1200, height: 340 } });
      await page.locator("#debug-close").click();
      console.log("Current debugger help image generated: OK");
    }

    for (const [name, viewport] of [["desktop", { width: 1200, height: 900 }],
      ["ipad", { width: 820, height: 1180 }], ["mobile", { width: 390, height: 844 }]]) {
      await page.setViewportSize(viewport);
      await page.goto(base + "/help/usage.html", { waitUntil: "networkidle" });
      assert.equal(await page.locator("h1").innerText(), "Bedienung & Oberfläche");
      assert.equal(await page.locator("#debuggen").innerText(), "Programme debuggen");
      assert.equal(await page.locator("table tbody tr").count(), 7);
      assert.match(await page.locator("body").innerText(), /Pygame und sas_pygame/);
      assert.match(await page.locator("body").innerText(), /NameError/);
      assert.doesNotMatch(await page.locator("body").innerText(), /Auf dem iPad muss/);
      assert.ok(await page.locator('img[src="debugger.png"]').evaluate(image => image.complete && image.naturalWidth === 1200));
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), name + " page must not overflow");
      assert.ok(await page.evaluate(() => [...document.querySelectorAll('a[href^="#"]')]
        .every(link => document.getElementById(link.hash.slice(1)))), "Section links must exist");
      await page.locator('nav a[href="#debuggen"]').click();
      await page.waitForFunction(() => Math.abs(document.getElementById("debuggen").getBoundingClientRect().top) < 2);
      await page.screenshot({ path: `/tmp/netbuch-help-debugger-${name}.png` });
      console.log(name + " debugger help content, navigation and layout: OK");
    }

    await page.setViewportSize({ width: 1200, height: 900 });
    await page.goto(base, { waitUntil: "domcontentloaded" });
    await page.locator("#hamburger-btn").click();
    await page.locator("#hilfe-btn").click();
    const help = page.frameLocator("#helpFrame");
    await help.getByRole("link", { name: /Bedienung & Oberfläche/ }).click();
    await help.locator('nav a[href="#debuggen"]').click();
    await page.waitForFunction(() => Math.abs(document.getElementById("helpFrame").contentDocument
      .getElementById("debuggen").getBoundingClientRect().top) < 2);
    assert.equal(await help.locator("#debuggen").isVisible(), true);
    await page.screenshot({ path: "/tmp/netbuch-help-debugger-dialog.png" });
    assert.deepEqual(errors, []);
    console.log("Updated chapter accessible inside IDE help: OK");
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
