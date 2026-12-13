# Responsive test report — Signal

Method: headless Chrome (Puppeteer, `/usr/bin/google-chrome`) against the live Vercel URL, full document
measured for horizontal overflow (`scrollWidth - clientWidth`) and for elements crossing the right edge.
Screenshots saved at 320, 390, 768, 1366 and 1920 for `/` and `/method`.

| Viewport | `/` overflow | `/method` overflow | Notes |
| --- | --- | --- | --- |
| 320 × 568 | 0 px | 0 px | single column; tables scroll inside their own container |
| 360 × 800 | 0 px | 0 px | single column |
| 375 × 812 | 0 px | 0 px | single column |
| 390 × 844 | 0 px | 0 px | single column |
| 430 × 932 | 0 px | 0 px | single column |
| 600 × 960 | 0 px | 0 px | two-column card grid starts at 640 px |
| 768 × 1024 | 0 px | 0 px | two-column grid, coverage rows get thumbnails |
| 1024 × 768 | 0 px | 0 px | sidebar rail appears at 1080 px, so still single column here |
| 1280 × 800 | 0 px | 0 px | three-column grid + sticky rail |
| 1366 × 768 | 0 px | 0 px | three-column grid + sticky rail |
| 1440 × 900 | 0 px | 0 px | type scale steps up at 1500 px |
| 1920 × 1080 | 0 px | 0 px | container caps at 1660 px, rail widens |

Result: no horizontal document overflow at any tested width on either page.

Known fault: on `/method` the evaluation and feed tables keep their tabular layout below ~700 px and scroll
horizontally inside `.table-wrap`. That is usable but it is not the card alternative a phone reader
deserves; it is recorded as a FAIL in `PRODUCTION_AUDIT.md`.

Touch and motion: interactive targets are at least 40 px tall, the sticky masthead collapses to a menu button
below 900 px, and `prefers-reduced-motion` disables the image and skeleton animations.

## Second pass — 13 Dec 2026, after the image-proxy fix

Playwright suite committed at `frontend/tests/responsive.spec.ts` (12 viewports, plus the lead story, filters,
search and the method page) and `frontend/tests/accessibility.spec.ts` (axe at 390, 768 and 1366 on `/` and
`/method`).

```
$ cd frontend && npx playwright test
21 passed (31.7s)
```

Console errors per viewport, measured in headless Chrome against the live URL after the fix that retires
unfetchable publisher images and pre-encodes the rest:

| Viewport | Console errors | Failed requests |
| --- | --- | --- |
| 320 × 568 | 0 | 0 |
| 390 × 844 | 0 | 0 |
| 768 × 1024 | 0 | 0 |
| 1366 × 768 | 0 | 0 |
| 1920 × 1080 | 0 | 0 |

Before that fix the same measurement showed one console error per desktop viewport, all from a single
`media.wired.com` image the proxy could not fetch (404, later 502 while the instance was busy validating
images). The URL is now retired at ingest, so the page asks for it once, never again, and the story shows
the typographic tile instead.


## Third pass — console and failed-request regression, all twelve viewports

A committed suite (`frontend/tests/console.spec.ts`) now fails on any console error or any request that
returns 4xx/5xx, on the coverage ordering, at all twelve viewports.

```
$ cd frontend && npx playwright test tests/console.spec.ts --reporter=line
12 passed (27.9s)
```

Zero console errors and zero failed requests at 320x568, 360x800, 375x812, 390x844, 430x932, 600x960,
768x1024, 1024x768, 1280x800, 1366x768, 1440x900 and 1920x1080, against the live URL.

The last defect this caught was a dead `media.wired.com` image on a story card. Two fixes followed: the image
proxy now retires a URL it cannot fetch from the `articles` and `clusters` rows (so it is never requested
again and the card falls back to the typographic tile), and the warm pass now pre-encodes the images of the
stories on the first screen of both orderings rather than the newest sixty articles.

## Twelve viewports, run 14 December 2026 against the live URL

`BASE_URL=https://ai-news-soumyadeep.vercel.app npx playwright test` -> 38 passed, 1 failed.

| Viewport | Result |
| --- | --- |
| 320x568, 360x800, 375x812, 390x844, 430x932 | pass |
| 600x960, 768x1024, 1280x800, 1366x768, 1440x900, 1920x1080 | pass |
| **1024x768** | **fail: 38 px of horizontal overflow** |

Cause: the lead headline ended in `(Connie Loizos/TechCrunch)`, a single token 484 px wide inside a 405 px
column, with no break opportunity in it. One viewport out of twelve, and no other viewport showed it.

Two changes follow, both committed and not yet deployed: `overflow-wrap: break-word` on `.lead__title` so a
long token can break when the line cannot fit, and the publisher credit rendered at 0.58em in the muted ink on
one line. The second is the better fix - at 1024 the same headline drops from fourteen lines to nine - and it
leaves the publisher's words untouched.

One failure earlier in the same run was a harness defect, not a page defect: the story-page test clicked the
centre of the link's bounding box, and a headline wrapping to fourteen lines has that centre in the gap between
two lines, so the click landed on the heading rather than the link. It now clicks the first line box.
