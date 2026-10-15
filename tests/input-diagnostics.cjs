const assert = require("node:assert/strict");
const { webkit } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

async function main() {
  const browser = await webkit.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1400, height: 950 } });
    page.setDefaultTimeout(90000);
    const errors = [];
    page.on("pageerror", error => { errors.push(error.message); console.error("PAGE:", error.message); });
    const base = process.env.DEBUG_URL || "http://127.0.0.1:8765/";
    await page.goto(base);
    await page.waitForFunction(() => window.pyodideReady);
    await page.evaluate(() => window.pyodideReady);
    assert.equal(await page.locator('[aria-label="Tastaturdiagnose"]').count(), 0);
    const url = new URL(base);
    url.searchParams.set("keyboardDiagnostics", "1");
    await page.goto(url.href);
    console.log("Diagnostics page loaded");
    await page.waitForFunction(() => typeof window.editor?.setValue === "function");
    await page.evaluate(() => window.pyodideReady);
    console.log("Python ready");
    const panel = page.locator('[aria-label="Tastaturdiagnose"]');
    await page.evaluate(() => window.editor.setValue(`import pygame
def main():
    pygame.init()
    screen = pygame.display.set_mode((320, 240))
    clock = pygame.time.Clock()
    running = True
    print('ready')
    while running:
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
        screen.fill('green')
        pygame.display.flip()
        clock.tick(30)
    pygame.quit()
main()
`));
    await page.locator("#run-icon").click();
    await page.waitForFunction(() => document.getElementById("output").textContent.includes("ready"));
    console.log("Game ready");
    await page.evaluate(() => document.activeElement.blur());
    assert.equal(await page.evaluate(() => document.activeElement.tagName), "BODY");
    await page.keyboard.press("ArrowRight");
    try {
      await page.waitForFunction(() => document.querySelector('[aria-label="Tastaturdiagnose"]').textContent.includes("Pygame: 2"), null, { timeout: 5000 });
    } catch (error) {
      console.error(await panel.innerText(), await page.locator("#output").innerText());
      throw error;
    }
    const text = await panel.innerText();
    assert.match(text, /DOM keydown ArrowRight code=ArrowRight keyCode=39 location=0 Ziel=body Fokus=body/);
    assert.match(text, /DOM keydown ArrowRight code=ArrowRight keyCode=39 location=0 Ziel=canvas Fokus=canvas/);
    assert.equal(await page.evaluate(() => document.activeElement.id), "canvas");
    assert.match(text, /Pygame type=768 key=1073741903/);
    assert.match(text, /Pygame type=769 key=1073741903/);
    await page.screenshot({ path: "/tmp/netbuch-keyboard-diagnostics.png" });
    await panel.screenshot({ path: "/tmp/netbuch-keyboard-focus-forwarding.png" });
    assert.deepEqual(errors, []);
    console.log("Opt-in keyboard diagnostics distinguish DOM and Pygame events: OK");
  } finally { await browser.close(); }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
