const assert = require("node:assert/strict");
const { chromium, webkit } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const source = `import pygame
def main():
    pygame.init()
    screen = pygame.display.set_mode((320, 240))
    clock = pygame.time.Clock()
    running = True
    print('ready')
    while running:
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN:
                print('key', pygame.key.name(event.key))
                if event.key == pygame.K_ESCAPE:
                    running = False
            if event.type == pygame.QUIT:
                running = False
        screen.fill('green')
        pygame.display.flip()
        clock.tick(30)
    pygame.quit()
main()
`;

async function main() {
  const safari = process.env.KEYBOARD_ENGINE === "webkit";
  const browser = await (safari ? webkit : chromium).launch({ headless: true,
    ...(safari ? {} : { executablePath: process.env.CHROME_PATH }) });
  try {
    const page = await browser.newPage({ viewport: { width: 1400, height: 950 } });
    page.setDefaultTimeout(90000);
    await page.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765/");
    await page.waitForFunction(() => typeof window.editor?.setValue === "function");
    await page.evaluate(() => window.pyodideReady);
    await page.evaluate(code => window.editor.setValue(code.replace("print('ready')", "raise RuntimeError('restart test')")), source);
    await page.locator("#run-icon").click();
    await page.waitForFunction(() => !window.__pythonRunActive && document.getElementById("output").textContent.includes("restart test"));
    for (let attempt = 0; attempt < 3; attempt++) {
      const first = "ready-first-" + attempt;
      const second = "ready-second-" + attempt;
      await page.evaluate(code => window.editor.setValue(code), source.replace("print('ready')", `print('${first}')`));
      await page.locator("#run-icon").click();
      await page.waitForFunction(token => document.getElementById("output").textContent.includes(token), first);
      // Restart an active game, including while its previous cleanup is pending.
      await page.evaluate(code => window.editor.setValue(code), source.replace("print('ready')", `print('${second}')`));
      await page.locator("#run-icon").click();
      await page.waitForFunction(token => document.getElementById("output").textContent.includes(token), second);
      await page.keyboard.press("ArrowRight");
      await page.waitForFunction(() => document.getElementById("output").textContent.includes("key right"), null, { timeout: 5000 });
      assert.equal(await page.evaluate(() => document.activeElement.id), "canvas");
      assert.equal(await page.locator("#canvas").isVisible(), true);
      await page.keyboard.press("Escape");
      await page.waitForFunction(() => !window.__pythonRunActive);
    }
    console.log("Pygame keyboard survives errors and active-game restarts: OK");
  } finally { await browser.close(); }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
