const assert = require("node:assert/strict");
const { webkit } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

async function check(browser, mobile) {
  const page = await browser.newPage({ viewport: mobile ? { width: 820, height: 1180 } : { width: 1400, height: 950 },
    deviceScaleFactor: mobile ? 2 : 1 });
  try {
    page.setDefaultTimeout(45000);
    await page.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765/", { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => window.turtleSetFitToDrawing && window.__setLayoutPreservingResizers);
    await page.evaluate(() => {
      window.__setLayoutPreservingResizers("canvas-output");
      const canvas = document.getElementById("turtleCanvas");
      canvas.style.display = "block";
      canvas.classList.add("show");
      window.turtleReset();
      window.speed(0);
      window.hideturtle();
      window.penup();
      for (const [x, y, color] of [[-1000, 700, "red"], [1000, 700, "magenta"],
        [1000, -700, "blue"], [-1000, -700, "green"]]) {
        window.goto(x, y);
        window.dot(100, color);
      }
      window.pensize(8);
      window.goto(-1000, 700);
      window.pendown();
      for (const [x, y] of [[1000, 700], [1000, -700], [-1000, -700], [-1000, 700]]) window.goto(x, y);
      window.penup();
      window.goto(-1300, 1000);
      window.write("Complete drawing", false, "left", ["Arial", 32, "normal"]);
      window.turtleFlush();
    });
    const scan = () => {
      const canvas = document.getElementById("turtleCanvas");
      const pixels = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
      const counts = { red: 0, magenta: 0, blue: 0, green: 0 };
      for (let i = 0; i < pixels.length; i += 4) {
        const [r, g, b, a] = pixels.subarray(i, i + 4);
        if (a < 200) continue;
        if (r > 200 && g < 40 && b < 40) counts.red++;
        if (r > 200 && g < 40 && b > 200) counts.magenta++;
        if (r < 40 && g < 40 && b > 200) counts.blue++;
        if (r < 40 && g > 80 && g < 180 && b < 40) counts.green++;
      }
      return counts;
    };
    assert.deepEqual(await page.evaluate(scan), { red: 0, magenta: 0, blue: 0, green: 0 });
    const logicalState = await page.evaluate(() => [window.xcor(), window.ycor(), window.heading()]);
    const before = await page.locator("#turtleCanvas").evaluate(canvas => canvas.toDataURL());
    await page.locator("#graphics-expand").click();
    await page.locator("#graphics-dialog").waitFor({ state: "visible" });
    for (const [color, count] of Object.entries(await page.evaluate(scan))) {
      assert.ok(count > 30, `${color} outside the original viewport must appear in the expanded view`);
    }
    assert.deepEqual(await page.evaluate(() => [window.xcor(), window.ycor(), window.heading()]), logicalState);
    const touchesEdge = await page.locator("#turtleCanvas").evaluate(canvas => {
      const pixels = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
      for (let y = 0; y < canvas.height; y++) {
        for (let x = 0; x < canvas.width; x++) {
          if (x > 1 && x < canvas.width - 2 && y > 1 && y < canvas.height - 2) continue;
          const i = (y * canvas.width + x) * 4;
          if (pixels[i + 3] && Math.min(pixels[i], pixels[i + 1], pixels[i + 2]) < 230) return true;
        }
      }
      return false;
    });
    assert.equal(touchesEdge, false, "Fitted text, line joins and dots must have a visible margin, not touch the clipping boundary");
    await page.screenshot({ path: `/tmp/netbuch-graphics-fit-${mobile ? "mobile" : "desktop"}.png` });
    await page.setViewportSize(mobile ? { width: 740, height: 1024 } : { width: 1100, height: 800 });
    for (const count of Object.values(await page.evaluate(scan))) assert.ok(count > 30);
    await page.setViewportSize(mobile ? { width: 820, height: 1180 } : { width: 1400, height: 950 });
    await page.locator("#graphics-restore").click();
    await page.locator("#graphics-dialog").waitFor({ state: "hidden" });
    assert.equal(await page.locator("#turtleCanvas").evaluate(canvas => canvas.toDataURL()), before,
      "Closing the enlarged view must restore the original drawing and its scale");
    await page.locator("#graphics-expand").click();
    await page.evaluate(() => {
      window.goto(2000, 1600);
      window.dot(100, "red");
      window.turtleFlush();
    });
    for (const count of Object.values(await page.evaluate(scan))) assert.ok(count > 30, "New drawing commands must update the fitted bounds");
    await page.keyboard.press("Escape");
    await page.locator("#graphics-dialog").waitFor({ state: "hidden" });
    console.log(`${mobile ? "Mobile/DPR 2" : "Desktop"}: clipped Turtle paths, text, live updates, resize, restore and logical state: OK`);
  } finally { await page.close(); }
}
async function main() {
  const browser = await webkit.launch({ headless: true });
  try { await check(browser, false); await check(browser, true); }
  finally { await browser.close(); }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
