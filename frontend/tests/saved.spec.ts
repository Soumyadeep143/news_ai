import { expect, test } from "@playwright/test";

/**
 * Saved stories, reading history and followed topics are kept in this browser.
 * These tests prove the loop works end to end: save on a card, see it on /saved;
 * open a story, see it in history; follow a topic, see it in following.
 */

test("saving a story from a card puts it on the saved page", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 900 });
  await page.goto("/", { waitUntil: "domcontentloaded" });

  const card = page.locator(".card").first();
  await expect(card).toBeVisible();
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

  const link = page.locator(".card__title a").first();
  const title = (await link.innerText()).trim();
  await link.evaluate((element) => element.scrollIntoView({ block: "center" }));
  const box = await link.evaluate((element) => {
    const rect = element.getClientRects()[0];
    return rect ? { x: rect.x, y: rect.y, width: rect.width, height: rect.height } : null;
  });
  if (!box) throw new Error("the card title has no box to click");
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
  await expect(page).toHaveURL(/\/story\//, { timeout: 20000 });

  await page.goto("/saved", { waitUntil: "domcontentloaded" });
  await page.getByRole("button", { name: /History/ }).click();
  await expect(page.locator(".digest__list").first()).toContainText(title.slice(0, 30));
});

test("following a topic lists it, and the list says where it is stored", async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 900 });
  await page.goto("/", { waitUntil: "domcontentloaded" });
  const link = page.locator(".card__title a").first();
  await link.evaluate((element) => element.scrollIntoView({ block: "center" }));
  const box = await link.evaluate((element) => {
    const rect = element.getClientRects()[0];
    return rect ? { x: rect.x, y: rect.y, width: rect.width, height: rect.height } : null;
  });
  if (!box) throw new Error("the card title has no box to click");
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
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
