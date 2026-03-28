import { test, expect } from "@playwright/test";

test.describe("PWA Manifest", () => {
  test("manifest.json is valid", async ({ page }) => {
    const resp = await page.goto("/manifest.json");
    expect(resp?.status()).toBe(200);

    const manifest = await resp?.json();
    expect(manifest.name).toBe("KotMoKouran");
    expect(manifest.short_name).toBe("KotMoKouran");
    expect(manifest.display).toBe("standalone");
    expect(manifest.icons).toBeDefined();
    expect(manifest.icons.length).toBeGreaterThan(0);
  });

  test("service worker is served", async ({ page }) => {
    const resp = await page.goto("/sw.js");
    expect(resp?.status()).toBe(200);
    const text = await resp?.text();
    expect(text).toContain("kotmokouran");
  });
});
