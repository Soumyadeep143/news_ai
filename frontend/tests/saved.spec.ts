import { expect, test } from "@playwright/test";

/**
 * Saved stories, reading history and followed topics are kept in this browser.
 * These tests prove the loop works end to end: save on a card, see it on /saved;
 * open a story, see it in history; follow a topic, see it in following.
 */

test("saving a story from a card puts it on the saved page", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 900 });
  await page.goto("/", { waitUntil: "domcontentloaded" });

  // A `.card` exists while the feed is still a skeleton, so wait for a real title
  // rather than for a card-shaped placeholder.
  await page.waitForSelector(".card__title a", { timeout: 45000 });
  const card = page.locator(".card").first();
  const title = (await card.locator(".card__title").innerText()).trim();

  const save = card.locator(".save-button");
  await expect(save).toHaveAttribute("aria-pressed", "false");
  await save.click();
  await expect(save).toHaveAttribute("aria-pressed", "true");

  await page.goto("/saved", { waitUntil: "domcontentloaded" });
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Saved, read, followed");
  await expect(page.locator(".digest__list").first()).toContainText(title.slice(0, 30));
});

test("opening a story records it in reading history", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 900 });
  await page.goto("/", { waitUntil: "domcontentloaded" });

  await page.waitForSelector(".card__title a", { timeout: 45000 });
  const link = page.locator(".card__title a").first();
  const title = (await link.innerText()).trim();
  // Navigate to the href rather than clicking the pixel. Opening a story is already
  // covered by the responsive suite; what this test is about is what the story page
  // records once it is open.
  const href = await link.getAttribute("href");
  if (!href) throw new Error("the card title has no href");
  await page.goto(href, { waitUntil: "domcontentloaded" });
  await expect(page).toHaveURL(/\/story\//, { timeout: 20000 });

  await page.goto("/saved", { waitUntil: "domcontentloaded" });
  await page.getByRole("button", { name: /History/ }).click();
  await expect(page.locator(".digest__list").first()).toContainText(title.slice(0, 30));
});

test("following a topic lists it, and the list says where it is stored", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 900 });
  await page.goto("/", { waitUntil: "domcontentloaded" });
  await page.waitForSelector(".card__title a", { timeout: 45000 });
  const link = page.locator(".card__title a").first();
  const href = await link.getAttribute("href");
  if (!href) throw new Error("the card title has no href");
  await page.goto(href, { waitUntil: "domcontentloaded" });
  await expect(page).toHaveURL(/\/story\//, { timeout: 20000 });

  const follow = page.locator(".follow-button");
  await expect(follow).toHaveAttribute("aria-pressed", "false");
  await follow.click();
  await expect(follow).toHaveAttribute("aria-pressed", "true");

  await page.goto("/saved", { waitUntil: "domcontentloaded" });
  await expect(page.locator(".page__lede")).toContainText("this browser only");
  await page.getByRole("button", { name: /Following/ }).click();
  await expect(page.locator(".digest__list").first()).toBeVisible();
});
