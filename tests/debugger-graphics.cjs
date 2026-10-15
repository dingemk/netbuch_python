const assert = require("node:assert/strict");
const { chromium, webkit } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

async function check(engine, ipad) {
  const browser = await engine.launch({ headless: true, ...(ipad ? {} : { executablePath: process.env.CHROME_PATH }) });
  try {
    const page = await browser.newPage({ viewport: { width: ipad ? 820 : 1400, height: ipad ? 1180 : 950 },
      ...(ipad ? { hasTouch: true, userAgent: "Mozilla/5.0 (iPad; CPU OS 27_0_1 like Mac OS X) AppleWebKit/605.1.15 Version/27.0 Mobile/15E148 Safari/605.1.15" } : {}) });
    page.setDefaultTimeout(120000);
    if (ipad) await page.addInitScript(() => { delete WebAssembly.Suspending; delete WebAssembly.promising; });
    page.on("pageerror", error => console.error("PAGE:", error.message));
    await page.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765", { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => window.editor && window.NetbuchDebugger);
    await page.evaluate(() => window.pyodideReady);

    async function start(source) {
      await page.evaluate(code => window.editor.setValue(code), source);
      await page.locator("#debug-icon").click();
      await page.waitForFunction(() => ["paused", "error"].includes(window.NetbuchDebugger.state));
      assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "paused", await page.locator("#debug-status").innerText());
    }
    async function finish() {
      await page.locator("#debug-continue").click();
      await page.waitForFunction(() => ["finished", "error"].includes(window.NetbuchDebugger.state));
      assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "finished", await page.locator("#debug-status").innerText());
    }
    async function close() { await page.locator("#debug-close").click(); }
    async function pixel(id, x, y) {
      return page.evaluate(({id,x,y}) => Array.from(document.getElementById(id).getContext("2d").getImageData(x,y,1,1).data), {id,x,y});
    }
    const label = ipad ? "iPad WebKit" : "Chrome";

    await start("from sas import *\nv = View(240, 160, 'Debug SaS')\nc = Circle(20, 20, 15, 'red')\nc.move(60, 0)\nv.wait(20)\nprint('sas done')\n");
    for (const line of [2,3,4]) {
      await page.locator("#debug-over").click();
      await page.waitForFunction(n => document.getElementById("debug-status").textContent.includes("Zeile " + n), line);
    }
    assert.deepEqual(await pixel("sasCanvas",30,30), [255,0,0,255]);
    assert.deepEqual(await pixel("sasCanvas",90,30), [255,255,255,255]);
    await page.locator("#debug-over").click();
    await page.waitForFunction(() => document.getElementById("debug-status").textContent.includes("Zeile 5"));
    assert.deepEqual(await pixel("sasCanvas",90,30), [255,0,0,255]);
    await finish();
    assert.deepEqual(await pixel("sasCanvas", 90, 30), [255,0,0,255]);
    assert.deepEqual(await pixel("sasCanvas", 30, 30), [255,255,255,255]);
    await page.screenshot({ path: `/tmp/netbuch-debugger-sas-${ipad ? "ipad" : "desktop"}.png` });
    await close();
    console.log(label, "SaS shapes, movement and wait: OK");

    await start("from sas import *\nv = View(240, 160)\nv.wait(60000)\nprint('must not run')\n");
    await page.locator("#debug-continue").click();
    await page.waitForTimeout(150);
    await page.locator("#debug-stop").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "stopped", null, {timeout:5000});
    assert.doesNotMatch(await page.locator("#output").innerText(), /must not run/);
    await close();
    console.log(label, "SaS long wait interruption: OK");

    await start("import matplotlib.pyplot as plt\nx = [0, 1, 2]\ny = [0, 2, 1]\nplt.plot(x, y, color='red')\nplt.title('Debug plot')\nplt.show()\nprint('plot done')\n");
    // Over steps must keep the original source line numbers.
    for (const line of [2,3,4,5]) {
      await page.locator("#debug-over").click();
      await page.waitForFunction(n => document.getElementById("debug-status").textContent.includes("Zeile " + n), line);
    }
    const redPixels = await page.evaluate(() => {
      const c = document.getElementById("mplCanvas");
      const d = c.getContext("2d").getImageData(0,0,c.width,c.height).data;
      let count = 0;
      for (let i=0;i<d.length;i+=4) if(d[i]>180 && d[i+1]<100 && d[i+2]<100 && d[i+3]) count++;
      return count;
    });
    assert.ok(redPixels > 100, "Actual plot pixels must appear before the next statement");
    await finish();
    await page.screenshot({ path: `/tmp/netbuch-debugger-mpl-${ipad ? "ipad" : "desktop"}.png` });
    assert.match(await page.locator("#output").innerText(), /plot done/);
    await close();
    console.log(label, "Matplotlib steps and real plot pixels: OK");

    await start("import matplotlib.pyplot as plt\nplt.plot([1, 2], [2, 1])\nplt.pause(60)\nprint('must not run')\n");
    await page.locator("#debug-continue").click();
    await page.waitForTimeout(150);
    await page.locator("#debug-stop").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "stopped", null, {timeout:5000});
    assert.doesNotMatch(await page.locator("#output").innerText(), /must not run/);
    await close();
    console.log(label, "Matplotlib pause interruption and repeated runs: OK");

    if (!ipad) {
      await start("import pygame\npygame.init()\ns = pygame.display.set_mode((240, 160))\npygame.display.set_caption('Debug Pygame')\ns.fill('white')\npygame.draw.circle(s, 'blue', (60, 60), 20)\npygame.display.flip()\nprint('pygame done')\n");
      await finish();
      await page.waitForTimeout(400);
      assert.deepEqual(await pixel("canvas",60,60), [0,0,255,255]);
      assert.equal(await page.locator("#canvas").isVisible(), true, "Pygame's final frame must be visible, not only present in its buffer");
      assert.equal(await page.locator("#pygame-caption").innerText(), "Debug Pygame");
      await page.setViewportSize({width:1100,height:800});
      await page.waitForTimeout(200);
      assert.deepEqual(await pixel("canvas",60,60), [0,0,255,255], "Resize must preserve the last Pygame frame");
      await page.screenshot({path:"/tmp/netbuch-debugger-pygame.png"});
      await close();
      console.log(label, "Pygame display, drawing and caption: OK");

      await start("import pygame\npygame.init()\ns = pygame.display.set_mode((240, 160))\nrunning = True\nwhile running:\n    for event in pygame.event.get():\n        if event.type == pygame.KEYDOWN:\n            print(pygame.key.name(event.key))\n            running = False\npygame.quit()\n");
      await page.locator("#debug-continue").click();
      await page.locator("#canvas").click({position:{x:30,y:30}});
      await page.keyboard.press("ArrowRight");
      await page.waitForFunction(() => ["finished", "error"].includes(window.NetbuchDebugger.state), null, {timeout:10000});
      assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "finished", await page.locator("#debug-status").innerText());
      assert.match(await page.locator("#output").innerText(), /right/);
      await close();
      console.log(label, "Pygame keyboard events in a responsive loop: OK");
    } else {
      await page.evaluate(() => window.editor.setValue("import pygame\n"));
      await page.locator("#debug-icon").click();
      await page.waitForFunction(() => window.NetbuchDebugger.state === "error");
      assert.match(await page.locator("#debug-status").innerText(), /Desktop-Debugger/);
      await close();
      console.log(label, "Pygame limitation is explicit: OK");
    }
    await page.evaluate(() => window.editor.setValue("print('normal after graphics')\n"));
    await page.locator("#run-icon").click();
    await page.waitForFunction(() => document.getElementById("output").textContent.includes("normal after graphics"));
    assert.equal(await page.evaluate(() => !!window.__canvasResizeLocked), false);
    console.log(label, "normal execution and cleanup: OK");
  } finally { await browser.close(); }
}

(async () => { await check(chromium, false); await check(webkit, true); })().catch(error => { console.error(error); process.exitCode = 1; });
