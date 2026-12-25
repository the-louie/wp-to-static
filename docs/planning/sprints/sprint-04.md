# Sprint 04 — louie.se shows its content fast and stands still while loading

**Status:** done (opened and closed 2026-12-25)
**Current ticket:** —
**Last completed:** T-03 (`done`)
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
| T-01 | Shrink the title font | 1 | — | B-012 | done | Live 2026-12-25 10:33, theme 92c4b5c, checked with speed.js: front page computer 3,588 → 242 ms (516 in the second run, 240 to 792); category computer 3,496 → 644 ms; phone loads fully in 2.5 s (19.7 before). Differs: the category page on a phone shows its first text after 2.8 s (19.9 before) because the theme hides the list until uikit has run, question 173 and B-023. Way back: `/docker/louie-se/theme-backups/20261225-font/style.css` on docker4 (also git 0f6b8ae), then a build. woff2 with Latin letters only: M PLUS Rounded 3,344 → 18 kB, VCR 74 → 17 kB; all 105 published and scheduled titles covered (2026-12-25). Put them in louie-theme's `assets/`, not in eisai-child as the handover says: hosting's OK covers only louie-theme, and the crawl follows the style sheet there without a change in the builder. Add `font-display: swap`. The old ttf files stay on the site for style sheets that browsers have cached. Done when live and speed.js shows the main content within 2.5 s on the front page and /category/projects/, phone and computer. |
| T-02 | Stop the page jumping 70 px on phones | 2 | T-01 | B-013 | done | Live 2026-12-25 10:41, theme 92c4b5c and 0441ce3, checked with speed.js: /projects/lou22-overview/ on a phone 0.261 → 0.001, all five pages at most 0.035. Two causes: the menu was two rows until uikit had run, and the lines broke anew when PT Sans arrived from Google. Looked the same at 390 and 1440 px before and after. ai-design-tells: nothing added; the fade-in (sign 33) was there before, question 173. Way back: `theme-backups/20261225-body-font/style.css` (git 92c4b5c). MAIN moves from 140 to 70 px when uikit starts the header. Reserve the final height in the CSS. Done when live and /projects/lou22-overview/ is under 0.1 on a phone (0.261 on 2026-12-25). |
| T-03 | Check that the pictures in all posts are scaled right and not too large | 4 | T-02 | B-022 | done | Live 2026-12-25 10:41, theme 92c4b5c and 0441ce3, checked with speed.js: /projects/lou22-overview/ on a phone 0.261 → 0.001, all five pages at most 0.035. Two causes: the menu was two rows until uikit had run, and the lines broke anew when PT Sans arrived from Google. Looked the same at 390 and 1440 px before and after. ai-design-tells: nothing added; the fade-in (sign 33) was there before, question 173. Way back: `theme-backups/20261225-body-font/style.css` (git 92c4b5c). For every published page: shown size on phone and computer against the size and kB loaded. Fix what the build or theme decides (srcset, sizes, lazy loading, format); pictures that must be replaced in a post go to blog as a list. Done when no post loads a picture much larger than it is shown, or the exceptions are listed with the reason. |

## Scope changes
- 2026-12-25: PT Sans is shown with `display=swap` (theme cfdde16), found by the closing qa; same go, same goal.

## Retro
Shipped, live since 2026-12-25 10:56 (`tools/speed/speed-2026-12-25-105648.json`):
- T-01: main content on a phone 2.0 → 0.7 s on the front page and posts, on a computer 3.6 → 0.8 s (front page), 3.5 → 0.7 s (category).
- T-02: layout shift at most 0.035 on all five pages, 0.261 before.
- T-03: too large picture files 187 → 94.

Not reached: the category page on a phone shows its first text after 2.75 s (question 173, B-023); 94 pictures (question 174, B-025).
qa: `__doc/code_reviews/20261225-1100_theme-and-picture-check.md`, 10 findings, 7 fixed, 3 accepted.
Lesson: the first picture scan changed the page it measured (it switched off lazy loading) and gave wrong findings → comment and test in `tools/pictures.*`.
Estimated 7 h, 3 of 3 tickets closed. Open backlog rows 5 before, 8 after: two follow-ups that wait for answers, and one backup clean-up.
