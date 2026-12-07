const assert = require("node:assert/strict");
const {chromium, webkit} = require(process.env.PLAYWRIGHT_MODULE || "playwright");

async function check(engine, ipad) {
  const browser = await engine.launch({headless:true, ...(ipad ? {} : {executablePath:process.env.CHROME_PATH})});
  try {
    const page = await browser.newPage({viewport:ipad ? {width:820,height:1180} : {width:1400,height:950},
      ...(ipad ? {hasTouch:true,userAgent:"Mozilla/5.0 (iPad; CPU OS 27_0_1 like Mac OS X) AppleWebKit/605.1.15 Version/27.0 Mobile/15E148 Safari/605.1.15"} : {})});
    page.setDefaultTimeout(90000);
    const errors = [];
    const executableRequests = [];
    await page.context().route(/\/lib\/python-(?:debugger|syntax)\.py(?:\?.*)?$/, route => {
      executableRequests.push(route.request().url());
      return route.fulfill({status:500,contentType:"text/html",body:"CGI scripts are not static files"});
    });
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(process.env.DEBUG_URL || "http://127.0.0.1:8765", {waitUntil:"domcontentloaded"});
    await page.waitForFunction(() => typeof window.editor?.setValue === "function" && window.NetbuchSyntaxChecker);
    await page.evaluate(() => window.pyodideReady);
    assert.equal(await page.evaluate(() => window.editor.__kind), ipad ? "codemirror6" : "monaco");

    async function source(code) {
      await page.evaluate(code => window.editor.setValue(code), code);
      await page.waitForFunction(() => !window.NetbuchSyntaxChecker.pending);
      return page.evaluate(() => window.NetbuchSyntaxChecker.diagnostics);
    }
    let diagnostics = await source("x = 5\nif x > 0\n    print(x)\n");
    assert.equal(diagnostics.length, 1);
    assert.equal(diagnostics[0].line, 2);
    assert.match(diagnostics[0].message, /Doppelpunkt/);
    assert.match(diagnostics[0].originalMessage, /expected ':'/);
    assert.match(await page.locator("#syntax-status").innerText(), /Zeile 2.*SyntaxError/);
    if (ipad) assert.ok(await page.locator(".cm-lintRange-error, .cm-lintPoint-error").count() > 0);
    else {
      const markers = await page.evaluate(() => monaco.editor.getModelMarkers({owner:"netbuch-syntax"}));
      assert.equal(markers[0].startLineNumber, 2);
      assert.equal(markers[0].severity, 8);
    }
    await page.screenshot({path:`/tmp/netbuch-syntax-${ipad ? "ipad" : "desktop"}.png`});
    assert.deepEqual(await source("x = 5\nif x > 0:\n    print(x)\n"), []);
    assert.equal(await page.locator("#syntax-status").isVisible(), false);
    if (ipad) assert.equal(await page.locator(".cm-lintRange-error, .cm-lintPoint-error").count(), 0);
    else assert.equal(await page.evaluate(() => monaco.editor.getModelMarkers({owner:"netbuch-syntax"}).length), 0);
    console.log(ipad ? "iPad syntax markers and repair: OK" : "Monaco syntax markers and repair: OK");

    diagnostics = await source("if True:\nprint('missing indent')\n");
    assert.equal(diagnostics[0].line, 2);
    assert.match(diagnostics[0].message, /IndentationError/);
    diagnostics = await source("print('\u{1f600}'); if True\n");
    assert.equal(diagnostics[0].column, 14);
    diagnostics = await source("repeat 3:\n    print('ok')\n");
    assert.deepEqual(diagnostics, []);
    diagnostics = await source("from jturtle import *\npencolor('turquoise')\npensize(5)\nrepeat 12\n    repeat 6:\n        forward(100)\n        right(60)\n    right(30)\n");
    assert.equal(diagnostics[0].line, 4);
    assert.match(diagnostics[0].message, /Doppelpunkt/);
    assert.equal(diagnostics[0].column, 1);
    assert.equal(diagnostics[0].endColumn, 10);
    for (const missing of ["repeat 3\n    print('ok')\n", "repeat 3 # count\n    print('ok')\n", "repeat 2 + 1\n    # body\n    print('ok')\n", "repeat 3\n"]) {
      diagnostics = await source(missing);
      assert.equal(diagnostics[0].line, 1);
      assert.match(diagnostics[0].message, /Doppelpunkt/);
    }
    assert.deepEqual(await source("repeat 3 print('ok')\n"), []);
    assert.deepEqual(await source("repeat 3:\n    repeat 2:\n        print('ok')\n"), []);
    assert.equal(await page.evaluate(() => window.extendPythonCode("repeat 3\n    print('ok')\n")), "for _ in range(3):\n    print('ok')\n");
    console.log(ipad ? "iPad repeat-block missing colon and inline compatibility: OK" : "Desktop repeat-block missing colon and inline compatibility: OK");
    diagnostics = await source("repeat 3:\n    print(\n");
    assert.equal(diagnostics[0].line, 2);
    assert.deepEqual(await source("await main()\n"), []);
    assert.deepEqual(await source("import not_installed\nraise RuntimeError('not executed')\n"), []);
    assert.deepEqual(await source(""), []);

    // Rapid changes must discard older asynchronous results.
    await page.evaluate(() => {
      const client = window.pyWorkerClient;
      window.__originalSyntaxCheck = client.checkSyntax;
      client.checkSyntax = async function(code) {
        const result = await window.__originalSyntaxCheck.call(this, code);
        await new Promise(resolve => setTimeout(resolve, 500));
        return result;
      };
      window.editor.setValue("if True\n    pass\n");
      setTimeout(() => window.editor.setValue("print('repaired')\n"), 370);
    });
    await page.waitForFunction(() => window.editor.getValue().includes("repaired") && !window.NetbuchSyntaxChecker.pending);
    assert.deepEqual(await page.evaluate(() => window.NetbuchSyntaxChecker.diagnostics), []);
    await page.evaluate(() => {
      window.pyWorkerClient.checkSyntax = window.__originalSyntaxCheck;
      delete window.__originalSyntaxCheck;
    });

    async function run() {
      await page.evaluate(async () => {
        window.__pythonRunActive = true;
        try { await window.runUserCode(window.editor.getValue()); }
        catch (_) { /* The friendly error reporter handles Python exceptions. */ }
        finally { window.__pythonRunActive = false; }
      });
    }
    const runtimeExample = ["from jturtle import *", "def n_eck(ecken, laenge):", "    forward(laenge)",
      "ecken = 6", ...Array(17).fill("# Beispiel"), "n_eck(cken, 150)"].join("\n");
    assert.deepEqual(await source(runtimeExample), []);
    await run();
    diagnostics = await page.evaluate(() => window.NetbuchSyntaxChecker.diagnostics);
    assert.equal(diagnostics[0]?.line, 22);
    assert.match(diagnostics[0].message, /NameError.*cken/);
    assert.match(await page.locator("#output").innerText(), /Name nicht definiert/);
    assert.match(await page.locator("#output .fe-what").innerText(), /cken.*nicht definiert/);
    assert.doesNotMatch(await page.locator("#output .fe-what").innerText(), /is not defined/);
    assert.match(await page.locator("#output .fe-raw").textContent(), /name 'cken' is not defined/);
    assert.match(await page.locator("#syntax-status").innerText(), /Zeile 22.*NameError/);
    if (ipad) assert.ok(await page.locator(".cm-lintRange-error, .cm-lintPoint-error").count() > 0);
    else assert.equal(await page.evaluate(() => monaco.editor.getModelMarkers({owner:"netbuch-syntax"})[0].startLineNumber), 22);
    await page.screenshot({path:`/tmp/netbuch-runtime-${ipad ? "ipad" : "desktop"}.png`});
    assert.deepEqual(await source(runtimeExample.replace("n_eck(cken,", "n_eck(ecken,")), []);
    await run();
    assert.deepEqual(await page.evaluate(() => window.NetbuchSyntaxChecker.diagnostics), []);

    // A compile result arriving after execution must not clear runtime errors.
    await page.evaluate(() => {
      const client = window.pyWorkerClient;
      window.__originalSyntaxCheck = client.checkSyntax;
      client.checkSyntax = async function(code) {
        const result = await window.__originalSyntaxCheck.call(this, code);
        window.__syntaxResultWaiting = true;
        await new Promise(resolve => { window.__releaseSyntaxResult = resolve; });
        return result;
      };
      window.editor.setValue("def divide():\n    return 1 / 0\ndivide()\n");
    });
    await page.waitForFunction(() => window.__syntaxResultWaiting);
    await run();
    await page.evaluate(() => window.__releaseSyntaxResult());
    await page.waitForFunction(() => !window.NetbuchSyntaxChecker.pending);
    diagnostics = await page.evaluate(() => window.NetbuchSyntaxChecker.diagnostics);
    assert.equal(diagnostics[0].line, 2);
    assert.match(diagnostics[0].message, /ZeroDivisionError/);
    await page.evaluate(() => {
      window.pyWorkerClient.checkSyntax = window.__originalSyntaxCheck;
      delete window.__originalSyntaxCheck;
      window.dispatchEvent(new Event("netbuch:program-start"));
    });
    assert.deepEqual(await page.evaluate(() => window.NetbuchSyntaxChecker.diagnostics), []);

    // Ignore library/startup/suffix locations and errors from an older source.
    await source("print('current')\n");
    await page.evaluate(() => {
      const current = window.editor.getValue();
      for (const [file, line, prefix, code] of [["/lib/internal.py", 1, 0, current],
        ["<exec>", 1, 2, current], ["<exec>", 50, 0, current], ["<exec>", 1, 0, "old()"]]) {
        window.reportPythonError(`Traceback (most recent call last):\n  File "${file}", line ${line}\nNameError: missing`,
          {userCode:code,prefixLines:prefix});
      }
    });
    assert.deepEqual(await page.evaluate(() => window.NetbuchSyntaxChecker.diagnostics), []);
    await source("value = missing_debug_name\n");
    await page.locator("#debug-icon").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "paused");
    await page.locator("#debug-continue").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "error");
    diagnostics = await page.evaluate(() => window.NetbuchSyntaxChecker.diagnostics);
    assert.equal(diagnostics[0].line, 1);
    assert.match(diagnostics[0].message, /NameError.*missing_debug_name/);
    assert.match(await page.locator("#debug-status").innerText(), /nicht definiert/);
    assert.match(await page.locator("#output .fe-what").innerText(), /missing_debug_name.*nicht definiert/);
    assert.match(await page.locator("#output .fe-raw").textContent(), /name 'missing_debug_name' is not defined/);
    await page.locator("#debug-close").click();
    await page.locator("#debug-panel").waitFor({state:"hidden"});
    console.log(ipad ? "iPad runtime markers, mapping, repair and debugger: OK" : "Desktop runtime markers, mapping, repair and debugger: OK");

    // Simulate a browser serving the pre-syntax-check worker from its cache.
    await page.evaluate(() => {
      window.__originalSyntaxCheck = window.pyWorkerClient.checkSyntax;
      window.pyWorkerClient.checkSyntax = async () => { throw new Error("unknown type: checkSyntax"); };
    });
    diagnostics = await source("repeat 12\n    print('cached worker')\n");
    assert.equal(diagnostics[0].line, 1);
    assert.match(diagnostics[0].message, /Doppelpunkt/);
    await page.evaluate(() => {
      window.pyWorkerClient.checkSyntax = window.__originalSyntaxCheck;
      delete window.__originalSyntaxCheck;
    });
    console.log(ipad ? "iPad cached-worker fallback: OK" : "Desktop cached-worker fallback: OK");

    // The fallback compiles in an isolated namespace in the existing main runtime.
    await page.evaluate(() => {
      window.__originalSyntaxCheck = window.pyWorkerClient.checkSyntax;
      window.pyWorkerClient.checkSyntax = undefined;
      window.__mainPy.globals.set("syntax_sentinel", 42);
    });
    diagnostics = await source("if True\n    pass\n");
    assert.equal(diagnostics[0].line, 1);
    assert.equal(await page.evaluate(() => window.__mainPy.runPython("syntax_sentinel")), 42);
    await page.evaluate(() => {
      window.pyWorkerClient.checkSyntax = window.__originalSyntaxCheck;
      delete window.__originalSyntaxCheck;
    });

    await source("value = 5\nprint(value)\n");
    await page.locator("#debug-icon").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "paused");
    await page.locator("#debug-continue").click();
    await page.waitForFunction(() => window.NetbuchDebugger.state === "finished");
    assert.match(await page.locator("#output").innerText(), /5/);
    await page.locator("#debug-close").click();
    await page.locator("#debug-panel").waitFor({state:"hidden"});
    await source("print('normal')\n");
    await page.locator("#run-icon").click();
    await page.waitForFunction(() => !window.__pythonRunActive && document.getElementById("output").textContent.includes("normal"));
    assert.deepEqual(errors, []);
    assert.deepEqual(executableRequests, [], "Python helpers must load as static .py.txt assets, never as CGI scripts");
    console.log(ipad ? "iPad syntax checks do not interfere with debugging or execution: OK" : "Desktop syntax checks do not interfere with debugging or execution: OK");
  } finally {await browser.close();}
}

(async () => {await check(chromium, false); await check(webkit, true);})().catch(error => {console.error(error);process.exitCode=1;});
