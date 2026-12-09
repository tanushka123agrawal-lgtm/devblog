/* Optional local Chromium smoke test. See README.md. */
const assert = require("node:assert/strict");
const { mkdtemp, rm } = require("node:fs/promises");
const { tmpdir } = require("node:os");
const { join, resolve } = require("node:path");
const { spawn } = require("node:child_process");
const { once } = require("node:events");
const { chromium } = require("playwright");

async function run() {
  const temp = await mkdtemp(join(tmpdir(), "devblog-smoke-"));
  let server, browser;
  try {
    server = spawn(process.env.PYTHON || "python3", ["server.py", "--port", "0", "--db", join(temp, "db.sqlite3")], {
      cwd: resolve(__dirname, ".."), stdio: ["ignore", "pipe", "pipe"]
    });
    const origin = await new Promise((resolveUrl, reject) => {
      const timeout = setTimeout(() => reject(new Error("Server failed to start")), 5000);
      let output = "";
      server.on("error", reject);
      server.stdout.on("data", chunk => {
        output += chunk.toString();
        const match = output.match(/http:\/\/127\.0\.0\.1:\d+/);
        if (match) { clearTimeout(timeout); resolveUrl(match[0]); }
      });
    });
    browser = await chromium.launch({headless: true, executablePath: process.env.CHROMIUM_PATH || undefined});
    const page = await browser.newPage({viewport: {width: 1440, height: 1000}});
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(origin);
    await page.locator("#counts").filter({hasText: "6 articles"}).waitFor();
    const cloud = page.getByRole("button", {name: "Cloud", exact: true});
    await cloud.focus();
    await page.keyboard.press("Enter");
    assert.equal(await cloud.getAttribute("aria-pressed"), "true");
    await page.locator("#counts").filter({hasText: "2 articles"}).waitFor();
    assert.equal(await page.locator("article").count(), 2);
    assert.equal(await page.locator('article[data-cat="Cloud"]').count(), 2);
    await page.locator("summary").first().click();
    assert.equal(await page.locator("details[open]").count(), 1);
    await page.getByLabel("Email address").fill("demo@example.com");
    await page.getByRole("button", {name: "Sign up"}).click();
    await page.getByRole("status").filter({hasText: "You're on the demo signup list."}).waitFor();
    for (const width of [1440, 768, 390, 320]) {
      await page.setViewportSize({width, height: 860});
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `Overflow at ${width}px`);
    }
    assert.deepEqual(errors, []);
    console.log("Browser smoke passed: keyboard filter, article disclosure, live signup, and four screen widths.");
  } finally {
    if (browser) await browser.close();
    if (server?.exitCode === null && server?.signalCode === null) {
      const exit = once(server, "exit");
      server.kill();
      await exit;
    }
    await rm(temp, {recursive: true, force: true});
  }
}
run().catch(error => { console.error(error); process.exitCode = 1; });
