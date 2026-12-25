# Sprint 05 — Lists shown at once, and lighter pictures

**Status:** in progress (opened 2026-12-25)
**Current ticket:** T-01 (`in-progress` — Show category and tag pages at once)
**Last completed:** —
**Budget:** 7h estimated (band 20–40h; every other row waits for a date)

Go for build and deploy: operator 2026-12-25 on the board, quoted by PM: "173 A" and "174 A".

## Goal
Category and tag pages show their posts without waiting for a script, and pages load pictures of the right size and format.

## Demo
`node tools/speed.js /category/projects/` within 2.5 s on a phone, and `node tools/pictures.js` with at most 10 files too large.

## Tickets
| ID | Title | Est h | Deps | From | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| T-01 | Show category and tag pages at once | 1 | — | B-023 | in-progress | Remove `data-uk-scrollspy` and `visibility: hidden` from the list heading, pictures, titles, texts and page numbers. The front page keeps its fade-in: the question was about category and tag pages. /blog/ uses the same template and follows. Done when speed.js reports the main content of /category/projects/ on a phone within 2.5 s. |
| T-02 | WebP copies and a 480 px size in the site builder | 6 | — | B-025 | todo | PNG and JPG, "originals kept as you described": in WordPress and behind the click. New stage after scrub: only `src` and `srcset` of `<img>` in pages; feeds, og:image and links keep the originals. Lossless where that is as small, so that text in screenshots stays sharp. Converted files are kept between builds, so autopublish stays fast. PM: compare a few pictures by eye before the deploy, measure page weight before and after. |

## Scope changes
(none)

## Retro
