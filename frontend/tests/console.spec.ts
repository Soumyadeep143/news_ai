import { expect, test } from "@playwright/test";

/**
 * A page that logs errors is a page with a defect, even when it renders.
 * This suite fails on any console error or any failed request, on the
 * coverage ordering, at every viewport the product is measured at.
 */
const VIEWPORTS = [
  { width: 320, height: 568 },
  { width: 360, height: 800 },
  { width: 375, height: 812 },
  { width: 390, height: 844 },
  { width: 430, height: 932 },
  { width: 600, height: 960 },
  { width: 768, height: 1024 },
  { width: 1024, height: 768 },
  { width: 1280, height: 800 },
  { width: 1366, height: 768 },
  { width: 1440, height: 900 },
  { width: 1920, height: 1080 },
];

for (const viewport of VIEWPORTS) {
  test(`no console errors at ${viewport.width}x${viewport.height}`, async ({ page }) => {
    const consoleErrors: string[] = [];
    const failedRequests: string[] = [];
    page.on("console", (message) => {
      if (message.type() === "error") consoleErrors.push(message.text());
    });
    page.on("pageerror", (error) => consoleErrors.push(String(error)));
    page.on("response", (response) => {
      if (response.status() >= 400) failedRequests.push(`${response.status()} ${response.url()}`);
    });

    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await page.goto("/?sort=coverage", { waitUntil: "networkidle" });
    await page.waitForTimeout(1200);

    expect(failedRequests, "requests that failed").toEqual([]);
    expect(consoleErrors, "console errors").toEqual([]);
  });
}
