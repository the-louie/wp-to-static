# Sprint 04 — louie.se shows its content fast and stands still while loading

**Status:** in progress (opened 2026-12-25)
**Current ticket:** T-01 (`in-progress` — Shrink the title font)
**Last completed:** —
**Budget:** 7h estimated (band 20–40h; every other row waits for a date)

Operator 2026-12-25: "Font and jump, go live, also review any images in blog posts to ensure that they are properly scaled and
not too large". That is the go for the deploys of T-01 and T-02.

## Goal
The five standard pages are within Google's limits for main content (2.5 s) and layout shift (0.1), and no post loads a picture
much larger than it is shown.

## Demo
`node tools/speed.js` before (`tools/speed/speed-2026-12-25-102613.json`) and after, and the list of pictures per post.

## Tickets
| ID | Title | Est h | Deps | From | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| T-01 | Shrink the title font | 1 | — | B-012 | in-progress | woff2 with Latin letters only: M PLUS Rounded 3,344 → 18 kB, VCR 74 → 17 kB; all 105 published and scheduled titles covered (2026-12-25). Put them in louie-theme's `assets/`, not in eisai-child as the handover says: hosting's OK covers only louie-theme, and the crawl follows the style sheet there without a change in the builder. Add `font-display: swap`. The old ttf files stay on the site for style sheets that browsers have cached. Done when live and speed.js shows the main content within 2.5 s on the front page and /category/projects/, phone and computer. |
| T-02 | Stop the page jumping 70 px on phones | 2 | T-01 | B-013 | todo | MAIN moves from 140 to 70 px when uikit starts the header. Reserve the final height in the CSS. Done when live and /projects/lou22-overview/ is under 0.1 on a phone (0.261 on 2026-12-25). |
| T-03 | Check that the pictures in all posts are scaled right and not too large | 4 | T-02 | B-022 | todo | For every published page: shown size on phone and computer against the size and kB loaded. Fix what the build or theme decides (srcset, sizes, lazy loading, format); pictures that must be replaced in a post go to blog as a list. Done when no post loads a picture much larger than it is shown, or the exceptions are listed with the reason. |

## Scope changes
(none)

## Retro
