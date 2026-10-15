const assert = require("node:assert/strict");
const fs = require("node:fs");
const { chromium, webkit } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const probe = `import pygame

def main():
    pygame.init()
    screen = pygame.display.set_mode((320, 240))
    clock = pygame.time.Clock()
    print('keyboard ready')
    keys_pressed = {pygame.K_RIGHT: False, pygame.K_LEFT: False, pygame.K_UP: False, pygame.K_DOWN: False}
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN:
                print('DOWN', pygame.key.name(event.key))
                if event.key in keys_pressed:
                    keys_pressed[event.key] = True
                if event.key == pygame.K_ESCAPE:
                    running = False
            elif event.type == pygame.KEYUP:
                print('UP', pygame.key.name(event.key))
                if event.key in keys_pressed:
                    keys_pressed[event.key] = False
        screen.fill('green' if any(keys_pressed.values()) else 'black')
        pygame.display.flip()
        clock.tick(30)
    pygame.quit()
    print('keyboard done')

main()
`;

async function main() {
  const safari = process.env.KEYBOARD_ENGINE === "webkit";
  const browser = await (safari ? webkit : chromium).launch({ headless: true,
    ...(safari ? {} : { executablePath: process.env.CHROME_PATH }) });
  try {
    const page = await browser.newPage({ viewport: { width: 1400, height: 950 } });
    page.setDefaultTimeout(90000);
    page.on("pageerror", error => console.error("PAGE:", error.message));
    page.on("requestfailed", request => console.error("REQUEST:", request.url(), request.failure()?.errorText));
    await page.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765", { waitUntil: "domcontentloaded" });
    try {
      await page.waitForFunction(() => typeof window.editor?.setValue === "function" && window.NetbuchDebugger, null, { timeout: 30000 });
    } catch (error) {
      console.error("Startup:", await page.evaluate(() => ({ editor: typeof window.editor, debugger: typeof window.NetbuchDebugger,
        output: document.getElementById("output")?.textContent })));
      throw error;
    }
    await page.evaluate(() => window.pyodideReady);

    async function start(source, debug) {
      await page.evaluate(code => window.editor.setValue(code), source);
      await page.mouse.move(1300, 900);
      await page.locator(debug ? "#debug-icon" : "#run-icon").click();
      if (debug) {
        await page.waitForFunction(() => ["paused", "error"].includes(window.NetbuchDebugger.state));
        assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "paused", await page.locator("#debug-status").innerText());
        await page.locator("#debug-continue").click();
      }
      await page.waitForFunction(() => document.getElementById("output").textContent.includes("keyboard ready") &&
        (window.__pythonRunActive || window.NetbuchDebugger.state === "running"));
      console.log(debug ? "Debugger input focus:" : "Normal input focus:", await page.evaluate(() => document.activeElement?.id));
    }
    async function finish(debug) {
      await page.waitForFunction(debug ? () => ["finished", "error"].includes(window.NetbuchDebugger.state) :
        () => !window.__pythonRunActive);
      assert.match(await page.locator("#output").innerText(), /keyboard done/);
      if (debug) {
        assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "finished", await page.locator("#debug-status").innerText());
        await page.locator("#debug-close").click();
        await page.locator("#debug-panel").waitFor({ state: "hidden" });
      }
    }
    for (const debug of (safari ? [false, false] : [false, true, false, true])) {
      await start(probe, debug);
      assert.equal(await page.evaluate(() => document.activeElement?.id), "canvas", "The game must receive focus before it finishes, without an extra canvas click");
      // macOS Safari can report dedicated arrows at the numpad location.
      for (const [key, keyCode, name] of [["ArrowRight", 39, "right"], ["ArrowDown", 40, "down"],
        ["ArrowLeft", 37, "left"], ["ArrowUp", 38, "up"]]) {
        const previous = await page.evaluate(value => (document.getElementById("output").textContent.match(new RegExp("DOWN " + value, "g")) || []).length, name);
        await page.evaluate(({ key, keyCode }) => {
          for (const type of ["keydown", "keyup"]) document.getElementById("canvas").dispatchEvent(new KeyboardEvent(type, {
            key, code: key, keyCode, which: keyCode, location: 3, bubbles: true, cancelable: true,
          }));
        }, { key, keyCode });
        await page.waitForFunction(({ name, previous }) => (document.getElementById("output").textContent.match(new RegExp("DOWN " + name, "g")) || []).length > previous,
          { name, previous }, { timeout: 5000 });
      }
      for (const [key, name] of [["ArrowRight", "right"], ["ArrowDown", "down"], ["ArrowLeft", "left"], ["ArrowUp", "up"]]) {
        await page.keyboard.down(key);
        await page.waitForFunction(value => document.getElementById("output").textContent.includes("DOWN " + value), name, { timeout: 5000 });
        await page.keyboard.up(key);
        await page.waitForFunction(value => document.getElementById("output").textContent.includes("UP " + value), name, { timeout: 5000 });
      }
      const previous = await page.evaluate(() => (document.getElementById("output").textContent.match(/DOWN right/g) || []).length);
      await page.evaluate(() => document.activeElement.blur());
      assert.equal(await page.evaluate(() => document.activeElement.tagName), "BODY");
      await page.keyboard.press("ArrowRight");
      await page.waitForFunction(count => (document.getElementById("output").textContent.match(/DOWN right/g) || []).length > count,
        previous, { timeout: 5000 });
      assert.equal(await page.evaluate(() => document.activeElement.id), "canvas", "Body-targeted arrow keys must recover game focus");
      const afterBody = await page.evaluate(() => (document.getElementById("output").textContent.match(/DOWN right/g) || []).length);
      await page.locator("#editor").click({ position: { x: 60, y: 40 } });
      await page.keyboard.press("ArrowRight");
      assert.notEqual(await page.evaluate(() => document.activeElement.id), "canvas", "Do not take arrow keys away from the editor");
      await page.locator("#canvas").click({ position: { x: 70, y: 70 } });
      assert.equal(await page.evaluate(() => document.activeElement?.id), "canvas");
      await page.keyboard.press("ArrowRight");
      await page.waitForFunction(count => (document.getElementById("output").textContent.match(/DOWN right/g) || []).length > count,
        afterBody, { timeout: 5000 });
      await page.keyboard.press("Escape");
      await finish(debug);
      console.log((debug ? "Debugger" : "Normal run") + " all arrow keydown/keyup events and Escape: OK");
    }

    if (process.env.PACMAN_SOURCE) {
      const source = fs.readFileSync(process.env.PACMAN_SOURCE, "utf8");
      await page.evaluate(async () => {
        for (const name of ["pacman.png", "pac_unten.png", "pac_links.png", "pac_oben.png", "ghost1.png"]) {
          const response = await fetch("turtle/pacmbilder/" + name);
          if (!response.ok) throw new Error("Missing game asset " + name);
          window.getFS().writeFile("/home/pyodide/" + name, new Uint8Array(await response.arrayBuffer()));
        }
      });
      for (const debug of (safari ? [false] : [false, true])) {
        await page.evaluate(code => window.editor.setValue(code), source);
        await page.mouse.move(1300, 900);
        await page.locator(debug ? "#debug-icon" : "#run-icon").click();
        if (debug) {
          await page.waitForFunction(() => window.NetbuchDebugger.state === "paused");
          await page.locator("#debug-continue").click();
        }
        const yellowX = minimum => {
          const canvas = document.getElementById("canvas");
          const data = canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
          let count = 0, sum = 0;
          for (let i = 0; i < data.length; i += 4) {
            if (data[i] > 150 && data[i + 1] > 130 && data[i + 2] < 80 && data[i + 3]) {
              count++; sum += (i / 4) % canvas.width;
            }
          }
          const x = count ? sum / count : 0;
          return minimum === undefined ? x : x > minimum;
        };
        await page.waitForFunction(yellowX);
        const before = await page.evaluate(yellowX);
        await page.keyboard.press("ArrowRight");
        await page.waitForFunction(yellowX, before + 15, { timeout: 5000 });
        const afterTap = await page.evaluate(yellowX);
        await page.keyboard.down("ArrowRight");
        await page.waitForFunction(yellowX, afterTap + 15, { timeout: 5000 });
        await page.keyboard.up("ArrowRight");
        await page.screenshot({ path: `/tmp/netbuch-pacman-keyboard-${debug ? "debugger" : "normal"}.png` });
        await page.keyboard.press("Escape");
        await page.waitForFunction(debug ? () => !["loading", "running", "paused", "stopping"].includes(window.NetbuchDebugger.state) :
          () => !window.__pythonRunActive);
        if (debug) {
          assert.equal(await page.evaluate(() => window.NetbuchDebugger.state), "finished", await page.locator("#debug-status").innerText());
          await page.locator("#debug-close").click();
          await page.locator("#debug-panel").waitFor({ state: "hidden" });
        }
        console.log((debug ? "Debugger" : "Normal run") + " original Pac-Man example moves with a short tap and held arrow keys: OK");
      }
    }
  } finally { await browser.close(); }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
