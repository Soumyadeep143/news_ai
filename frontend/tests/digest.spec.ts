import { test, expect } from "@playwright/test";

/**
 * The digest and the related-stories block both shipped with defects that a
 * green suite never noticed: the plural helper rendered "storys", and nothing
 * asserted the related section rendered at all. These two tests fail on both.
 */

test("the digest renders its sections and says 'stories', not 'storys'", async ({ page }) => {
  await page.goto("/digest");
  await expect(page.locator(".digest__section").first()).toBeVisible({ timeout: 45_000 });

  const text = await page.locator("body").innerText();
  expect(text, "the plural helper must not emit 'storys'").not.toMatch(/\bstorys\b/i);
  expect(text).toMatch(/\bstories\b/i);

  expect(await page.locator(".digest__section").count()).toBeGreaterThan(0);
  const links = page.locator('.digest__section a[href^="/story/"]');
  expect(await links.count()).toBeGreaterThan(0);

  await links.first().click();
  await expect(page).toHaveURL(/\/story\/st-/);
  await expect(page.locator("h1")).toBeVisible({ timeout: 30_000 });
});

test("related stories render for a story the API has matches for, with the terms they share", async ({
  page,
  request,
}) => {
  const list = await request.get("/api/stories?limit=15");
  expect(list.ok()).toBeTruthy();
  const stories: { id: string }[] = (await list.json()).stories ?? [];
  expect(stories.length).toBeGreaterThan(0);

  let chosen: { id: string; count: number } | null = null;
  for (const story of stories) {
    const res = await request.get(`/api/stories/${story.id}/related?limit=5`);
    if (!res.ok()) continue;
    const body = await res.json();
    const count = (body.related ?? []).length;
    if (count > 0) {
      chosen = { id: story.id, count };
      break;
    }
  }
  test.skip(!chosen, "no recent story had a related match; the corpus is the limit, not the UI");

  await page.goto(`/story/${chosen!.id}`);
  await expect(page.locator(".related__item").first()).toBeVisible({ timeout: 45_000 });
  await expect(page.locator(".related__item")).toHaveCount(chosen!.count, { timeout: 30_000 });

  const meta = await page.locator(".related__meta").first().innerText();
  expect(meta).toMatch(/shares .+/);

  const note = await page.locator(".related p.related__note").innerText();
  expect(note).toMatch(/compared/);
});
