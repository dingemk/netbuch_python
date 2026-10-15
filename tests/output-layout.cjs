const assert = require("node:assert/strict");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH });
  try {
    for (const viewport of [{width:1400,height:950}, {width:820,height:1180}]) {
      const page = await browser.newPage({viewport});
      page.setDefaultTimeout(90000);
      await page.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765", {waitUntil:"domcontentloaded"});
      await page.waitForFunction(() => window.editor && window.NetbuchDebugger);
      await page.evaluate(() => window.pyodideReady);

      async function select(layout) {
        await page.locator("#hamburger-btn").click();
        await page.locator("#layout-select").selectOption(layout);
      }
      async function fullOutput(debug = false) {
        const boxes = await page.evaluate(() => {
          const rect = id => {
            const {top,bottom,height} = document.getElementById(id).getBoundingClientRect();
            return {top,bottom,height};
          };
          return {right:rect("right"), output:rect("output"), debug:rect("debug-panel")};
        });
        assert.ok(Math.abs(boxes.output.bottom - boxes.right.bottom) <= 1, JSON.stringify(boxes));
        assert.ok(Math.abs(boxes.output.top - (debug ? boxes.debug.bottom : boxes.right.top)) <= 1, JSON.stringify(boxes));
        for (const id of ["canvas-wrap", "resizer-h", "files-panel"]) assert.equal(await page.locator("#" + id).isVisible(), false);
      }

      await select("output");
      await fullOutput();
      await page.evaluate(() => window.editor.setValue("for n in range(500):\n    print(n)\n"));
      await page.locator("#run-icon").click();
      await page.waitForFunction(() => !window.__pythonRunActive && document.getElementById("output").textContent.includes("499"));
      await fullOutput();
      assert.ok(await page.evaluate(() => document.getElementById("output").scrollHeight > document.getElementById("output").clientHeight));
      await page.screenshot({path:`/tmp/netbuch-output-layout-${viewport.width}.png`});

      await select("canvas-output");
      assert.equal(await page.locator("#canvas-wrap").isVisible(), true);
      assert.equal(await page.evaluate(() => document.getElementById("output").classList.contains("layout-output-only")), false);
      assert.equal(await page.evaluate(() => getComputedStyle(document.getElementById("output")).maxHeight), "300px");
      await select("output-files");
      assert.equal(await page.locator("#files-panel").isVisible(), true);
      await select("output");
      await fullOutput();

      await page.evaluate(() => window.editor.setValue("value = 5\nprint(value)\n"));
      await page.locator("#debug-icon").click();
      await page.waitForFunction(() => window.NetbuchDebugger.state === "paused");
      await fullOutput(true);
      await page.locator("#debug-close").click();
      await page.locator("#debug-panel").waitFor({state:"hidden"});
      await fullOutput();
      await page.setViewportSize({width:viewport.width,height:viewport.height-150});
      await fullOutput();
      console.log(`Output-only fills the right pane at ${viewport.width}px, including layout switches, scrolling and debugger: OK`);
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(error => {console.error(error); process.exitCode = 1;});
