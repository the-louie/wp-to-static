# Sprint 05 — Lists shown at once, and lighter pictures

**Status:** done (opened and closed 2026-12-25)
**Current ticket:** —
**Last completed:** T-03 (`done` — 24ed87e)
**Budget:** 10h estimated (band 20–40h; every other row waits for a date)

Go for build and deploy: operator 2026-12-25 on the board, quoted by PM: "173 A" and "174 A".

## Goal
Category and tag pages show their posts without waiting for a script, and pages load pictures of the right size and format.

## Demo
`node tools/speed.js /category/projects/` within 2.5 s on a phone, and `node tools/pictures.js` with at most 10 files too large.

## Tickets
| ID | Title | Est h | Deps | From | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| T-01 | Show category and tag pages at once | 1 | — | B-023 | done | Landed in theme e7a4057, live 2026-12-25 11:30 (go "173 A"): main content of /category/projects/ on a phone 0.71 s, first text was 2.75 s; computer 0.67 → 0.30 s; shows also with scripts off; menu and footer follow on these pages; redirects 173 requests, 0 wrong. Signs of AI design: scroll fade-in (33) removed from the lists, kept on the front page. Backup on docker4 `/docker/louie-se/theme-backups/20261225-lists-at-once/` (B-026); way back: copy it over the theme, build, upload, 3 min. Was: Remove `data-uk-scrollspy` and `visibility: hidden` from the list heading, pictures, titles, texts and page numbers. The front page keeps its fade-in: the question was about category and tag pages. /blog/ uses the same template and follows. Done when speed.js reports the main content of /category/projects/ on a phone within 2.5 s. |
| T-02 | WebP copies and a 480 px size in the site builder | 6 | — | B-025 | done | Landed in 3b914aa, live 2026-12-25 11:42 (go "174 A"): pictures in the pages 395 → 105 MB, too large files 94 → 10, front page on a computer 574 → 335 kB, 418 copies compared by calculation and 4 by eye; redirects 0 wrong. Reviewed by an independent reader before the deploy, 9 findings. Way back: `--skip pictures`, 3 min; the originals are still in place. Was: PNG and JPG, "originals kept as you described": in WordPress and behind the click. New stage after scrub: only `src` and `srcset` of `<img>` in pages; feeds, og:image and links keep the originals. Lossless where that is as small, so that text in screenshots stays sharp. Converted files are kept between builds, so autopublish stays fast. PM: compare a few pictures by eye before the deploy, measure page weight before and after. |
| T-03 | Remove the GPS position from the photos the site publishes | 3 | T-02 | B-027 | done | Landed in 24ed87e, live 2026-12-25 11:48; review fixes 3d48501, live 12:01, 0 of 956 again. Before: 956 files (954 JPG, 2 MP4; 476 in /content/, 480 in the old /wp-content/). After: 0 of 3,058 on the server; 0 of 956 downloaded from outside at 11:51, after hosting cleared 230 old copies from Cloudflare (11:50). Way back for the old folder: blog's backup of 2026-12-24 (B-015). Go: operator "190 A", quoted by PM, "take B-027 next". New stage `positions`; also the old folder `/wp-content/`, which is still served. Done when a download of every affected file shows 0 positions. |

## Scope changes
- 2026-12-25: T-03 added, urgent: 194 photos and videos on the live site showed where they were taken (question 190). Budget 10h.

## Retro
Shipped, all live 2026-12-25:
- T-01: main content of /category/projects/ on a phone after 0.7 s; first text took 2.75 s before.
- T-02: pictures in the pages 395 → 105 MB; too large files 94 → 10.
- T-03: files that show where they were taken 956 → 0.

Demo reached: 698 ms, and 10 files too large.
qa: `__doc/code_reviews/20261225-1155_pictures-and-positions.md`, 11 rows fixed, 4 accepted.
Estimated 10 h, 3 of 3 tickets closed. Open backlog rows 8 before, 8 after (B-023 and B-025 done, B-028 and B-029 new).
Lesson: photos were published with their position for six years, as nobody had looked → a check in every build that stops the upload; shared with PM for the other sites.
Lesson: cron builds from the working tree, so half-finished code could have gone live with a scheduled post → a line in `CLAUDE.md`.
