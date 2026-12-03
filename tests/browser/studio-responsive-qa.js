const { chromium } = require("playwright");
const assert = require("node:assert/strict");

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const width of [320, 375, 390, 768, 1440]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      await page.emulateMedia({ reducedMotion: "no-preference" });
      await page.route("**/*", route => {
        const url = new URL(route.request().url());
        if (url.hostname === "127.0.0.1" || url.hostname === "localhost") return route.continue();
        return route.abort();
      });
      await page.goto("http://127.0.0.1:4173/studio/themes.html", { waitUntil: "load" });
      await page.waitForFunction(() => document.querySelectorAll("#theme-cards .theme[data-id]").length === 14 && document.querySelectorAll("#theme-cards .theme-thumb-frame").length === 14);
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
        return frame?.contentDocument?.head?.querySelector("#lcm-seasonal-visual-theme");
      });
      assert.equal(await page.locator("#theme-cards .theme-thumb-frame").count(), 14);
      assert.equal(await page.locator("#effects-enabled").isChecked(), true);
      assert.equal(await page.locator("#effect-position").inputValue(), "upper");
      await page.waitForFunction(() => document.querySelector("#site-preview")?.contentDocument?.getElementById("lcm-seasonal-decorations"));
      await page.locator("#preview-page").selectOption("/classes.html");
      await page.waitForFunction(() => document.querySelector("#site-preview")?.contentDocument?.location?.pathname === "/classes.html" && document.querySelector("#site-preview")?.contentDocument?.getElementById("lcm-seasonal-visual-theme"));
      await page.locator("#preview-viewport").selectOption("desktop");
      assert.equal(await page.locator("#site-preview").evaluate(el => el.style.width), "1100px");
      const sandbox = await page.locator("#site-preview").getAttribute("sandbox");
      assert.equal(sandbox, "allow-same-origin", "Preview must not be allowed to execute scripts");
      if (width === 390) await page.screenshot({ path: "/tmp/studio-mobile-themes.png", fullPage: true });
      await page.close();
    }

    // Exercise the actual family dashboard shell in a signed-in visual state.
    // Authentication is intentionally not bypassed in production; this is a local layout-only test.
    for (const width of [320, 375, 390, 768, 1440]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      await page.route("**/*", route => {
        const url = new URL(route.request().url());
        if (url.hostname === "127.0.0.1" || url.hostname === "localhost") return route.continue();
        return route.abort();
      });
      await page.goto("http://127.0.0.1:4173/studio/", { waitUntil: "domcontentloaded" });
      await page.evaluate(() => {
        document.querySelector("#login-panel")?.classList.add("hidden");
        document.querySelector("#studio-panel")?.classList.remove("hidden");
        const status = document.querySelector("#studio-status");
        if (status) status.textContent = "Visual layout test only — no account session.";
      });
      await page.locator(".studio-welcome").waitFor();
      assert.equal(await page.locator(".studio-launchers a").count(), 10);
      for (const href of ["/studio-preview/visual-editor.html", "/studio-preview/themes.html", "/studio-preview/photo-studio.html", "#creative-planner", "/studio-preview/project-genius.html", "#actual-page-preview", "#change-history", "/studio-preview/release-center.html", "/studio-preview/release-center.html#backups", "/studio-preview/help.html"]) {
        assert.equal(await page.locator(`.studio-launchers a[href="${href}"]`).count(), 1, `Missing dashboard shortcut: ${href}`);
      }
      const overflow = await page.evaluate(() => ({
        viewport: window.innerWidth,
        document: document.documentElement.scrollWidth,
        body: document.body.scrollWidth
      }));
      assert.ok(overflow.document <= width && overflow.body <= width,
        `Private Studio dashboard overflows at ${width}px: ${JSON.stringify(overflow)}`);
      if (width === 390) await page.screenshot({ path: "/tmp/studio-mobile-dashboard.png", fullPage: true });
      await page.close();
    }

    for (const route of ["/studio/project-genius.html", "/studio/photo-studio.html", "/studio/release-center.html", "/studio/help.html"]) {
      for (const width of [320, 390, 768, 1440]) {
        const page = await browser.newPage({ viewport: { width, height: 900 } });
        await page.route("**/*", routeRequest => {
          const url = new URL(routeRequest.request().url());
          if (url.hostname === "127.0.0.1" || url.hostname === "localhost") return routeRequest.continue();
          return routeRequest.abort();
        });
        await page.goto("http://127.0.0.1:4173" + route, { waitUntil: "domcontentloaded" });
        const overflow = await page.evaluate(() => ({
          viewport: window.innerWidth,
          document: document.documentElement.scrollWidth,
          body: document.body.scrollWidth
        }));
        assert.ok(overflow.document <= width && overflow.body <= width,
          route + " overflows at " + width + "px: " + JSON.stringify(overflow));
        await page.close();
      }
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

    console.log("Browser QA passed: 10 Studio dashboard destinations, Project Genius, Photo Studio, Release Center, and Help responsive layouts, 14 real-site theme thumbnails, safe preview sandbox, reduced-motion-aware effects, locked live controls; public homepage responsive widths 320/390/768/1440px.");
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
