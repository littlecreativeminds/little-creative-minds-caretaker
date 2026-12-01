const { chromium } = require("playwright");
const assert = require("node:assert/strict");

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const width of [320, 375, 390, 768, 1440]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      await page.route("**/*", route => {
        const url = new URL(route.request().url());
        if (url.hostname === "127.0.0.1" || url.hostname === "localhost") return route.continue();
        return route.abort();
      });
      await page.goto("http://127.0.0.1:4173/studio/themes.html", { waitUntil: "load" });
      await page.waitForFunction(() => document.querySelectorAll("#theme-cards .theme[data-id]").length === 14);
      const overflow = await page.evaluate(() => ({
        viewport: window.innerWidth,
        document: document.documentElement.scrollWidth,
        body: document.body.scrollWidth
      }));
      assert.ok(overflow.document <= width && overflow.body <= width,
        `Seasonal Studio overflows at ${width}px: ${JSON.stringify(overflow)}`);

      assert.equal(await page.locator("#activate-theme").isDisabled(), true);
      assert.equal(await page.locator("#restore-theme").isDisabled(), true);
      await page.locator("#site-preview").scrollIntoViewIfNeeded();
      await page.locator('#theme-cards button[data-id="halloween"]').click();
      assert.equal(await page.locator('#theme-cards button[data-id="halloween"]').getAttribute("aria-pressed"), "true");
      await page.waitForFunction(() => {
        const frame = document.querySelector("#site-preview");
        return frame?.contentDocument?.head?.querySelector("#lcm-private-theme-preview");
      });
      const sandbox = await page.locator("#site-preview").getAttribute("sandbox");
      assert.equal(sandbox, "allow-same-origin", "Preview must not be allowed to execute scripts");
      if (width === 390) await page.screenshot({ path: "/tmp/studio-mobile-themes.png", fullPage: true });
      await page.close();
    }

    for (const width of [320, 390, 768, 1440]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      await page.route("**/*", route => {
        const url = new URL(route.request().url());
        if (url.hostname === "127.0.0.1" || url.hostname === "localhost") return route.continue();
        return route.abort();
      });
      await page.goto("http://127.0.0.1:4173/", { waitUntil: "load" });
      const overflow = await page.evaluate(() => ({
        viewport: window.innerWidth,
        document: document.documentElement.scrollWidth,
        body: document.body.scrollWidth
      }));
      assert.ok(overflow.document <= width && overflow.body <= width,
        `Public homepage overflows at ${width}px: ${JSON.stringify(overflow)}`);
      await page.close();
    }

    console.log("Browser QA passed: 14 theme cards, safe preview sandbox, locked live controls, and responsive widths 320/375/390/768/1440px.");
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
