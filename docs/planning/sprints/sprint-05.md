# Sprint 05 — Lists shown at once, and lighter pictures

**Status:** in progress (opened 2026-12-25)
**Current ticket:** T-02 (`in-progress` — WebP copies and a 480 px size)
**Last completed:** T-01 (`done` — theme e7a4057)
**Budget:** 7h estimated (band 20–40h; every other row waits for a date)

Go for build and deploy: operator 2026-12-25 on the board, quoted by PM: "173 A" and "174 A".

## Goal
Category and tag pages show their posts without waiting for a script, and pages load pictures of the right size and format.

## Demo
`node tools/speed.js /category/projects/` within 2.5 s on a phone, and `node tools/pictures.js` with at most 10 files too large.

## Tickets
| ID | Title | Est h | Deps | From | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| T-01 | Show category and tag pages at once | 1 | — | B-023 | done | Landed in theme e7a4057, live 2026-12-25 11:30 (go "173 A"): main content of /category/projects/ on a phone 0.71 s, first text was 2.75 s; computer 0.67 → 0.30 s; shows also with scripts off; menu and footer follow on these pages; redirects 173 requests, 0 wrong. Signs of AI design: scroll fade-in (33) removed from the lists, kept on the front page. Backup on docker4 `/docker/louie-se/theme-backups/20261225-lists-at-once/` (B-026); way back: copy it over the theme, build, upload, 3 min. Was: Remove `data-uk-scrollspy` and `visibility: hidden` from the list heading, pictures, titles, texts and page numbers. The front page keeps its fade-in: the question was about category and tag pages. /blog/ uses the same template and follows. Done when speed.js reports the main content of /category/projects/ on a phone within 2.5 s. |
| T-02 | WebP copies and a 480 px size in the site builder | 6 | — | B-025 | in-progress | PNG and JPG, "originals kept as you described": in WordPress and behind the click. New stage after scrub: only `src` and `srcset` of `<img>` in pages; feeds, og:image and links keep the originals. Lossless where that is as small, so that text in screenshots stays sharp. Converted files are kept between builds, so autopublish stays fast. PM: compare a few pictures by eye before the deploy, measure page weight before and after. |

## Scope changes
(none)

## Retro
