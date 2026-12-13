import { expect, test } from "@playwright/test";

const VIEWPORTS = [
  { name: "small mobile", width: 320, height: 568 },
  { name: "standard mobile", width: 360, height: 800 },
  { name: "mobile 375", width: 375, height: 812 },
  { name: "mobile 390", width: 390, height: 844 },
  { name: "large mobile", width: 430, height: 932 },
  { name: "small tablet", width: 600, height: 960 },
  { name: "tablet", width: 768, height: 1024 },
  { name: "large tablet", width: 1024, height: 768 },
  { name: "laptop", width: 1280, height: 800 },
  { name: "laptop 1366", width: 1366, height: 768 },
  { name: "desktop", width: 1440, height: 900 },
  { name: "monitor", width: 1920, height: 1080 },
];

for (const viewport of VIEWPORTS) {
  test(`home has no horizontal overflow at ${viewport.width}x${viewport.height}`, async ({ page }) => {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await page.goto("/", { waitUntil: "networkidle" });
    await expect(page.getByRole("heading", { level: 1 }).or(page.locator(".lead__title")).first()).toBeVisible();

    const overflow = await page.evaluate(() => {
      const element = document.documentElement;
      return element.scrollWidth - element.clientWidth;
    });
    expect(overflow, `${viewport.name} overflows horizontally`).toBeLessThanOrEqual(1);
  });
}

test("the lead story, filters and search all work", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.goto("/", { waitUntil: "networkidle" });

  const lead = page.locator(".lead__title a").first();
  await expect(lead).toBeVisible();

  // Category filter narrows the feed and updates the URL.
  await page.getByRole("button", { name: /^Industry/ }).click();
  await expect(page).toHaveURL(/category=Industry/);
  await expect(page.locator(".card, .lead")).not.toHaveCount(0);

  // Search reaches the API and reports a count.
  await page.getByRole("searchbox", { name: "Search stories" }).fill("Nvidia");
  await expect(page.locator(".section__note")).toContainText(/stor(y|ies)/, { timeout: 20_000 });
});

test("a story page renders coverage with original links", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.goto("/", { waitUntil: "networkidle" });
  const leadTitle = page.locator(".lead__title a").first();
  // Centre the link, then click the point it occupies. Playwright's own click
  // waits for the element to be "stable", and on this page it never is: the
  // masthead rewrites its freshness line on every poll and the lead story
  // re-renders with it, so the box keeps changing under the actionability check.
  // A real mouse click at the measured centre is the same interaction without
  // that wait, and the URL assertion still proves the story opened.
  await leadTitle.evaluate((element) => element.scrollIntoView({ block: "center" }));
  // The first line box, not the union of all of them: a headline wraps to many
  // lines and the centre of the union falls in the gap between two lines, where a
  // mouse click lands on the heading rather than the link inside it. That is how
  // this test failed while the link itself worked.
  const box = await leadTitle.evaluate((element) => {
    const rect = element.getClientRects()[0];
    return rect ? { x: rect.x, y: rect.y, width: rect.width, height: rect.height } : null;
  });
  if (!box) throw new Error("the lead story title has no box to click");
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
  await expect(page).toHaveURL(/\/story\//);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  const externalLinks = page.locator('.coverage__title a[href^="http"]');
  await expect(externalLinks.first()).toBeVisible();
  const count = await externalLinks.count();
  expect(count).toBeGreaterThan(0);
});

test("the method page shows a measured evaluation", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 768 });
  await page.goto("/method", { waitUntil: "networkidle" });
  await expect(page.locator(".metric__label").first()).toHaveText(/Precision/i);
  await expect(page.locator(".metric__value").first()).toHaveText(/%/);
});
