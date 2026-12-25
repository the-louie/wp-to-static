# Sprint 03 — louie-site owns the publishing and the speed tools

**Status:** in progress (opened 2026-12-25)
**Current ticket:** T-02 (`in-progress` — Take the speed and redirect checks into this repo)
**Last completed:** T-01 (`done` — takeover confirmed)
**Budget:** 4.5h estimated (band 20–40h; every other row waits for an answer or a date)

## Goal
louie-site owns autopublish, the site builder, the theme, redirects and page speed, confirmed in writing by both sessions, and
no scheduled post misses its time.

## Demo
`docs/handover/blog.md` has both dates at sections 1 to 5, and `speed.js` and `check_redirects.py` run from this repo.

## Tickets
| ID | Title | Est h | Deps | From | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| T-01 | Confirm the takeover from blog | 1 | — | B-016 | done | Checked against live 2026-12-25, reading only: the cron lines match, no open failure in the log, WP 1309 is scheduled for 12-29 15:49 without an open check, redirects 0 wrong of 173, 22 theme files on dev the same as git (PHP files not compared: needs docker4), 180 tests pass. blog agreed to the split and both dates are written at sections 1 to 5; crosslink_mestalk.py stays with blog until after 12-29. |
| T-02 | Take the speed and redirect checks into this repo | 3 | T-01 | B-017 | in-progress | `speed.js`, `speed.test.js`, `speed/` and `check_redirects.py` from `/code/misc/blog/texts/louie.se/seo/`. Run the 9 tests, `qa-testquality` and `qa` (never run on speed.js). Tell blog when its copies can go. Done when both run from here and the README names them. |
| T-03 | Correct the outdated part of autopublish/README.md | 0.5 | T-01 | B-018 | todo | Its last section says guard_lou22 has a cron line; the line is gone. The guards and one-shot jobs are missing. Done when the README lists the jobs that are in the crontab. |

## Scope changes
(none)

## Retro
