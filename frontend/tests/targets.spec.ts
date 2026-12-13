import { expect, test } from "@playwright/test";

/**
 * WCAG 2.2 AA 2.5.8, target size (minimum): every standalone control needs a
 * 24x24 CSS px hit area. The criterion exempts a target that sits inside a
 * sentence or block of text, and one that has an equivalent target elsewhere on
 * the page, so this test has to make that distinction rather than count every
 * small box. Counting every small box is what turned a real finding into a
 * false alarm on a previous pass.
 *
 * Measured on the live build on 13 December 2026 this found 31 source links at
 * 154x16, "How the merge rule works" at 176x15 and the utility-bar refresh
 * control at 102x17, none of them exempt.
 */

const VIEWPORTS = [
  { width: 390, height: 844 },
  { width: 768, height: 1024 },
  { width: 1366, height: 768 },
];

const PAGES = ["/", "/method"];

type Small = {
  tag: string;
  text: string;
  width: number;
  height: number;
  inlineInText: boolean;
};

async function smallControls(page: import("@playwright/test").Page): Promise<Small[]> {
  return page.evaluate(() => {
    const selector =
      'a[href], button, input:not([type="hidden"]), select, textarea, [role="button"], [tabindex]:not([tabindex="-1"])';
    const found: Small[] = [];
    for (const element of Array.from(document.querySelectorAll(selector))) {
      const rect = element.getBoundingClientRect();
      const style = getComputedStyle(element);
      if (style.display === "none" || style.visibility === "hidden") continue;
      if (rect.width === 0 || rect.height === 0) continue;
      if (rect.width >= 24 && rect.height >= 24) continue;

      // In-sentence exemption: the parent's text is longer than the control's
      // own label, which means the control sits inside a run of prose.
      const parent = element.parentElement;
      const parentText = parent ? (parent as HTMLElement).innerText.trim() : "";
      const ownText = ((element as HTMLElement).innerText || (element as HTMLInputElement).value || "").trim();
      found.push({
        tag: element.tagName.toLowerCase(),
        text: ownText.slice(0, 40),
        width: Math.round(rect.width),
        height: Math.round(rect.height),
        inlineInText: parentText.length > ownText.length + 3 && parentText !== ownText,
      });
    }
    return found;
  });
}

for (const viewport of VIEWPORTS) {
  for (const path of PAGES) {
    test(`no standalone control under 24x24 at ${viewport.width}x${viewport.height} ${path}`, async ({ page }) => {
      await page.setViewportSize(viewport);
      await page.goto(path, { waitUntil: "domcontentloaded" });
      await page.waitForLoadState("networkidle").catch(() => undefined);
      await expect(page.locator("body")).toBeVisible();

      const standalone = (await smallControls(page)).filter((control) => !control.inlineInText);
      const described = standalone.map(
        (control) => `${control.tag} "${control.text}" ${control.width}x${control.height}`,
      );
      expect(described, `standalone controls under 24x24 on ${path} at ${viewport.width}px`).toEqual([]);
    });
  }
}
