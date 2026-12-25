# Sprint 03 — louie-site owns the publishing and the speed tools

**Status:** done (opened and closed 2026-12-25)
**Current ticket:** —
**Last completed:** T-03 (`done` — commit `e1b0eef`)
**Budget:** 4.5h estimated (band 20–40h; every other row waits for an answer or a date)

## Goal
louie-site owns autopublish, the site builder, the theme, redirects and page speed, confirmed in writing by both sessions, and
no scheduled post misses its time.

## Demo
`docs/handover/blog.md` has both dates at sections 1 to 5, and `speed.js` and `check_redirects.py` run from this repo.

## Tickets
| ID | Title | Est h | Deps | From | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| T-01 | Confirm the takeover from blog | 1 | — | B-016 | done | Checked against live 2026-12-25, reading only: the cron lines match, no open failure in the log, WP 1309 is scheduled for 12-29 15:49 without an open check, redirects 0 wrong of 173, all 60 theme files on docker4 the same as git, 180 tests pass. blog agreed to the split and both dates are written at sections 1 to 5; crosslink_mestalk.py stays with blog until after 12-29. |
| T-02 | Take the speed and redirect checks into this repo | 3 | T-01 | B-017 | done | Landed in cc155a9. `speed.js`, `speed.test.js`, `speed/` and `check_redirects.py` from `/code/misc/blog/texts/louie.se/seo/`. Run the 9 tests, `qa-testquality` and `qa` (never run on speed.js). Tell blog when its copies can go. Done when both run from here and the README names them. |
| T-03 | Correct the outdated part of autopublish/README.md | 0.5 | T-01 | B-018 | done | Landed in e1b0eef. Its last section says guard_lou22 has a cron line; the line is gone. The guards and one-shot jobs are missing. Done when the README lists the jobs that are in the crontab. |

## Scope changes
(none)

## Retro
Shipped:
- T-01: takeover from blog confirmed in writing at sections 1 to 5; no job, cron line or live file changed for it.
- T-02: both checks run from `tools/`. Tests in the repo 180 → 195 (pytest) and 9 → 14 (speed.js).
- T-03: the autopublish README lists the jobs that are in the crontab.
- Outside the tickets, on the operator's typed word: `guard_lou22.py` and four old theme backups on docker4 deleted.

qa: `__doc/code_reviews/20261225-1100_speed-and-redirect-checks.md`, 12 findings, 9 fixed, 3 accepted.
Lesson: both checks turned a failed measurement into a good result (0 ms, or a removed host) → tests for each case, `tools/speed.test.js` and `tests/test_check_redirects.py`.
Not shipped: nothing. Estimated 4.5 h, 3 of 3 tickets closed.
