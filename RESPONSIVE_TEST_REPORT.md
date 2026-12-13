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
